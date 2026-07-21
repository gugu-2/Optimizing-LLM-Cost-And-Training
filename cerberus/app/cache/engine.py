"""
Cerberus Cache Engine
=====================
Hybrid 4-layer cache:
  Layer 1 → Exact Cache   (Redis hash lookup — O(1), ~0.3ms)
  Layer 2 → Semantic Cache (TurboVecStore SIMD ANN search — ~8ms, no Docker required)
  Layer 3 → Tweak Engine   (partial match → cheap model edit — ~500ms)
  Layer 4 → LLM miss       (full generation — routed to providers)

When USE_MOCK_CACHE=true (no Docker), all storage is in-process Python
dicts and lists. The interface is 100% identical — swap to real backends
by flipping the env var and starting Docker containers.
"""
# NOTE: TweakEngine is imported lazily to avoid circular imports
# It lives in app.cache.tweak_engine and uses google-generativeai directly.

from __future__ import annotations

import asyncio
import hashlib
import json
import logging
import re
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Optional

from app.core.config import settings
from app.cache.ttl_classifier import ttl_classifier

logger = logging.getLogger("cerberus.cache")

# ──────────────────────────────────────────────────────────────────────
# Data models
# ──────────────────────────────────────────────────────────────────────

@dataclass
class CacheHit:
    response_text: str
    source: str          # "exact" | "semantic" | "tweak"
    similarity: float    # 1.0 for exact, cosine score for semantic/tweak
    vector_id: Optional[str] = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class TenantConfig:
    tenant_id: str
    similarity_threshold: float = 0.90
    tweak_threshold_low: float = 0.75
    tier: str = "free"
    rate_limit_rpm: int = 60

# ──────────────────────────────────────────────────────────────────────
# Prompt utilities
# ──────────────────────────────────────────────────────────────────────

_FILLER = re.compile(
    r"\b(please|kindly|hey|hi|hello|could you|can you|would you|"
    r"i need you to|i want you to|i'd like you to)\b",
    re.IGNORECASE,
)

def normalize_prompt(text: str) -> str:
    """Canonical form so 'Please explain K8s' == 'explain k8s'."""
    text = text.lower().strip()
    text = _FILLER.sub("", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def hash_prompt(tenant_id: str, text: str) -> str:
    """SHA-256 of (tenant_id + canonical prompt) — namespace isolated."""
    canonical = normalize_prompt(text)
    return hashlib.sha256(f"{tenant_id}:{canonical}".encode()).hexdigest()

# ──────────────────────────────────────────────────────────────────────
# Layer 1: Exact Cache  (mock in-memory OR real Redis)
# ──────────────────────────────────────────────────────────────────────

class MockExactCache:
    """In-process dict. Zero deps. Identical interface to RedisExactCache."""
    def __init__(self):
        self._store: dict[str, tuple[str, float]] = {}   # hash → (response, expires_at)

    async def get(self, key: str) -> Optional[str]:
        entry = self._store.get(key)
        if entry and entry[1] > time.monotonic():
            return entry[0]
        return None

    async def set(self, key: str, value: str, ttl: int = 3600):
        self._store[key] = (value, time.monotonic() + ttl)

    async def delete(self, key: str):
        self._store.pop(key, None)

    async def ping(self) -> bool:
        return True

    async def close(self):
        pass


class RedisExactCache:
    """Real Redis backend — used when USE_MOCK_CACHE=false."""
    def __init__(self, url: str):
        import redis.asyncio as aioredis
        self._redis = aioredis.from_url(url, decode_responses=True)

    async def get(self, key: str) -> Optional[str]:
        return await self._redis.get(f"cerberus:exact:{key}")

    async def set(self, key: str, value: str, ttl: int = 3600):
        await self._redis.setex(f"cerberus:exact:{key}", ttl, value)

    async def delete(self, key: str):
        await self._redis.delete(f"cerberus:exact:{key}")

    async def ping(self) -> bool:
        return await self._redis.ping()

    async def close(self):
        await self._redis.aclose()

# ──────────────────────────────────────────────────────────────────────
# Layer 2: Semantic Cache  (mock cosine in-memory OR real Qdrant)
# ──────────────────────────────────────────────────────────────────────

@dataclass
class VectorEntry:
    id: str
    vector: list[float]
    payload: dict[str, Any]
    created_at: float = field(default_factory=time.monotonic)


class MockVectorStore:
    """In-process ANN using brute-force cosine. Fine for dev & small datasets."""
    def __init__(self):
        self._entries: list[VectorEntry] = []

    def _cosine(self, a: list[float], b: list[float]) -> float:
        dot = sum(x * y for x, y in zip(a, b))
        norm_a = sum(x * x for x in a) ** 0.5
        norm_b = sum(x * x for x in b) ** 0.5
        if norm_a == 0 or norm_b == 0:
            return 0.0
        return dot / (norm_a * norm_b)

    async def search(
        self, tenant_id: str, vector: list[float], top_k: int = 5
    ) -> list[tuple[float, VectorEntry]]:
        results = []
        for entry in self._entries:
            if entry.payload.get("tenant_id") != tenant_id:
                continue
            score = self._cosine(vector, entry.vector)
            results.append((score, entry))
        results.sort(key=lambda x: x[0], reverse=True)
        return results[:top_k]

    async def upsert(self, tenant_id: str, vector: list[float], payload: dict) -> str:
        vid = str(uuid.uuid4())
        self._entries.append(VectorEntry(
            id=vid,
            vector=vector,
            payload={**payload, "tenant_id": tenant_id},
        ))
        return vid

    async def delete(self, vector_id: str):
        self._entries = [e for e in self._entries if e.id != vector_id]

    async def ping(self) -> bool:
        return True
        
    async def close(self):
        pass


class TurboVecStore:
    """Local, pure-Rust, high-performance turbovec backend."""
    def __init__(self, dim: int = 768, bit_width: int = 4):
        import os
        import json
        import numpy as np
        from turbovec import IdMapIndex
        
        self.dim = dim
        self.bit_width = bit_width
        self.data_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "data")
        os.makedirs(self.data_dir, exist_ok=True)
        
        self.index_path = os.path.join(self.data_dir, "semantic_cache.tvim")
        self.payload_path = os.path.join(self.data_dir, "semantic_payloads.json")
        
        self._next_id = 1
        self._payloads: dict[int, VectorEntry] = {}
        
        if os.path.exists(self.index_path) and os.path.exists(self.payload_path):
            self._index = IdMapIndex.load(self.index_path)
            with open(self.payload_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                for k, v in data.items():
                    k_int = int(k)
                    self._payloads[k_int] = VectorEntry(
                        id=v["id"],
                        vector=[], # don't need to load vector into memory, only payloads
                        payload=v["payload"]
                    )
                    self._next_id = max(self._next_id, k_int + 1)
            logger.info(f"[TURBOVEC] Loaded {len(self._payloads)} vectors from disk.")
        else:
            self._index = IdMapIndex(dim=self.dim, bit_width=self.bit_width)
            logger.info("[TURBOVEC] Initialized empty index.")

    async def _save(self):
        import json
        self._index.write(self.index_path)
        data = {
            k: {"id": v.id, "payload": v.payload}
            for k, v in self._payloads.items()
        }
        with open(self.payload_path, "w", encoding="utf-8") as f:
            json.dump(data, f)

    async def search(
        self, tenant_id: str, vector: list[float], top_k: int = 5
    ) -> list[tuple[float, Any]]:
        import numpy as np
        
        # Build allowlist of uint64 IDs that belong to this tenant
        allowed = [k for k, v in self._payloads.items() if v.payload.get("tenant_id") == tenant_id]
        if not allowed:
            return []
            
        allowed_arr = np.array(allowed, dtype=np.uint64)
        vec_arr = np.array([vector], dtype=np.float32)
        
        scores, ids = self._index.search(vec_arr, k=top_k, allowlist=allowed_arr)
        
        results = []
        # turbovec search for single query returns list of lists, but for IdMapIndex search it returns scores, ids
        # scores[0], ids[0] if single query, or just flat arrays depending on binding. 
        # Actually it returns (scores, indices) of shape (num_queries, k)
        for score, id_ in zip(scores[0], ids[0]):
            if id_ != np.iinfo(np.uint64).max: # turbovec pads with max int if not enough results
                results.append((float(score), self._payloads[int(id_)]))
        return results

    async def upsert(self, tenant_id: str, vector: list[float], payload: dict) -> str:
        import numpy as np
        import uuid
        
        vid_int = self._next_id
        self._next_id += 1
        vid_str = str(uuid.uuid4())
        
        self._payloads[vid_int] = VectorEntry(id=vid_str, vector=[], payload={**payload, "tenant_id": tenant_id})
        
        self._index.add_with_ids(
            np.array([vector], dtype=np.float32), 
            np.array([vid_int], dtype=np.uint64)
        )
        
        # Fire-and-forget save
        import asyncio
        asyncio.create_task(self._save())
        return vid_str

    async def delete(self, vector_id: str):
        # Find integer ID corresponding to string UUID
        target_int_id = None
        for k, v in self._payloads.items():
            if v.id == vector_id:
                target_int_id = k
                break
                
        if target_int_id is not None:
            del self._payloads[target_int_id]
            self._index.remove(target_int_id)
            import asyncio
            asyncio.create_task(self._save())

    async def ping(self) -> bool:
        return True

    async def close(self):
        await self._save()

# ──────────────────────────────────────────────────────────────────────
# Embedding service
# ──────────────────────────────────────────────────────────────────────

class EmbeddingService:
    """
    Uses Google GenAI embeddings (text-embedding-004) to avoid local binary dependencies
    on Windows 3.13.
    """
    def __init__(self, model_name: str = "text-embedding-004"):
        # Force text-embedding-004 if the user tries to pass an OS model, since we use Gemini here
        self._model_name = "text-embedding-004"
        self._dim = 768
        self._client = None

    def _get_client(self):
        if self._client is None:
            from google import genai
            from app.core.config import settings
            self._client = genai.Client(api_key=settings.GEMINI_API_KEY)
        return self._client

    async def embed(self, text: str) -> list[float]:
        try:
            client = self._get_client()
            loop = asyncio.get_running_loop()
            
            response = await loop.run_in_executor(
                None,
                lambda: client.models.embed_content(
                    model=self._model_name,
                    contents=text,
                )
            )
            return response.embeddings[0].values
        except Exception as e:
            logger.error(f"Embedding failed: {e}")
            import random, math
            v = [random.gauss(0, 1) for _ in range(self._dim)]
            n = math.sqrt(sum(x*x for x in v))
            return [x/n for x in v]

    @property
    def dim(self) -> int:
        return self._dim

# TweakEngine is in app.cache.tweak_engine (uses google-generativeai, no litellm)
from app.cache.tweak_engine import TweakEngine

# ──────────────────────────────────────────────────────────────────────
# Main Cache Orchestrator
# ──────────────────────────────────────────────────────────────────────

class CacheOrchestrator:
    """
    Combines all cache layers into one clean interface.

    Usage:
        hit = await orchestrator.lookup(tenant_cfg, prompt)
        if hit:
            return hit.response_text    # served from cache
        # else: generate with LLM, then:
        await orchestrator.store(tenant_cfg, prompt, llm_response)
    """

    def __init__(self):
        self._exact: MockExactCache | RedisExactCache | None = None
        self._vectors: MockVectorStore | TurboVecStore | None = None
        self._embedder: EmbeddingService | None = None
        self._tweak: TweakEngine | None = None
        self._ready = False

    async def initialize(self):
        if self._ready:
            return

        logger.info("Initializing cache orchestrator (USE_MOCK_CACHE=%s)…", settings.USE_MOCK_CACHE)

        if settings.USE_MOCK_CACHE:
            self._exact = MockExactCache()
            self._vectors = MockVectorStore()
        else:
            self._exact = RedisExactCache(settings.REDIS_URL)
            self._vectors = TurboVecStore(dim=768, bit_width=4)

        self._embedder = EmbeddingService(settings.EMBEDDING_MODEL)
        self._tweak = TweakEngine()  # uses gemini-1.5-flash internally
        self._ready = True
        logger.info("Cache orchestrator ready.")

    async def close(self):
        if self._ready:
            if self._exact:
                await self._exact.close()
            if self._vectors:
                await self._vectors.close()
            logger.info("Cache orchestrator closed.")

    # ── Public API ───────────────────────────────────────────────────

    async def lookup(
        self, tenant: TenantConfig, prompt: str
    ) -> Optional[CacheHit]:
        """
        Check all cache layers. Returns the first hit found, or None.
        """
        assert self._ready, "Call orchestrator.initialize() first"

        key = hash_prompt(tenant.tenant_id, prompt)

        # ── Layer 1: Exact match ─────────────────────────────────
        raw = await self._exact.get(key)
        if raw:
            logger.info("[EXACT HIT] tenant=%s", tenant.tenant_id)
            return CacheHit(response_text=raw, source="exact", similarity=1.0)

        # ── Layer 2 & 3: Semantic + Tweak ────────────────────────
        vector = await self._embedder.embed(normalize_prompt(prompt))
        hits = await self._vectors.search(tenant.tenant_id, vector, top_k=3)

        if hits:
            top_score, top_entry = hits[0]
            cached_text = top_entry.payload.get("response_text", "")

            if top_score >= tenant.similarity_threshold:
                # Full semantic hit — return as-is
                logger.info("[SEMANTIC HIT] tenant=%s sim=%.3f", tenant.tenant_id, top_score)
                return CacheHit(
                    response_text=cached_text,
                    source="semantic",
                    similarity=top_score,
                    vector_id=top_entry.id,
                )

            if top_score >= tenant.tweak_threshold_low:
                # Partial match — invoke Tweak Engine
                logger.info(
                    "[TWEAK PATH] tenant=%s sim=%.3f → cheap model edit",
                    tenant.tenant_id, top_score,
                )
                tweaked = await self._tweak.tweak(
                    original_prompt=top_entry.payload.get("prompt", ""),
                    cached_response=cached_text,
                    new_prompt=prompt,
                    similarity=top_score,
                )
                return CacheHit(
                    response_text=tweaked,
                    source="tweak",
                    similarity=top_score,
                    metadata={"base_vector_id": top_entry.id},
                )

        logger.info("[CACHE MISS] tenant=%s", tenant.tenant_id)
        return None

    async def store(
        self,
        tenant: TenantConfig,
        prompt: str,
        response_text: str,
    ) -> None:
        """Write a fresh LLM response into both exact and semantic caches."""
        assert self._ready

        key = hash_prompt(tenant.tenant_id, prompt)
        vector = await self._embedder.embed(normalize_prompt(prompt))

        # Determine Smart TTL based on prompt volatility
        volatility_tier, smart_ttl = ttl_classifier.classify(prompt)
        
        # Write to exact cache (only if not REALTIME)
        if smart_ttl > 0:
            await self._exact.set(key, response_text, ttl=smart_ttl)
            logger.info(f"[CACHE STORE] tenant={tenant.tenant_id} ttl={smart_ttl}s ({volatility_tier})")
        else:
            logger.info(f"[CACHE STORE] tenant={tenant.tenant_id} skipped exact cache (REALTIME)")

        # Write to vector cache
        await self._vectors.upsert(
            tenant_id=tenant.tenant_id,
            vector=vector,
            payload={
                "prompt": prompt,
                "response_text": response_text,
                "prompt_hash": key,
                "stored_at": time.time(),
            },
        )
        logger.info("[CACHE STORE] tenant=%s", tenant.tenant_id)

    async def invalidate(self, tenant: TenantConfig, prompt: str):
        """Remove a specific prompt from all caches (e.g., stale data)."""
        key = hash_prompt(tenant.tenant_id, prompt)
        await self._exact.delete(key)
        # Note: vector store deletion requires the vector_id — handle via
        # the vector_id returned from a prior lookup if needed.

    async def health(self) -> dict[str, bool]:
        return {
            "exact_cache": await self._exact.ping() if self._exact else False,
            "vector_store": await self._vectors.ping() if self._vectors else False,
            "embedding_service": self._embedder is not None,
        }


# Module-level singleton
orchestrator = CacheOrchestrator()
