"""
Cerberus Context Caching (Gateway KV Cache Proxy)
=================================================
Intercepts massive system prompts (RAG contexts) and automatically
registers them with the LLM provider's native Context Caching API.

This avoids re-uploading and re-computing the KV cache for the same
10,000+ token context on every request.
"""

import hashlib
import logging
import time
from typing import Optional
from google import genai
from google.genai import types

from app.core.config import settings

logger = logging.getLogger("cerberus.context_cache")

# Minimum length of a system prompt (in characters) to trigger auto-caching.
# ~32,000 characters is roughly 8,000 tokens.
MIN_CONTEXT_LENGTH = 32_000

class ContextCacheManager:
    def __init__(self):
        # Maps SHA-256 hash of the system prompt to a Cache object pointer from the provider.
        # Format: { "hash": "cachedContents/12345" }
        # In a production environment, this would be stored in PostgreSQL/Redis.
        self._cache_pointers: dict[str, str] = {}
        # We need a dedicated Gemini client for cache management
        self.client = genai.Client(api_key=settings.GEMINI_API_KEY)
        
    def _hash_content(self, content: str) -> str:
        return hashlib.sha256(content.encode('utf-8')).hexdigest()

    def get_or_create_cache(self, system_prompt: str, model_name: str) -> Optional[str]:
        """
        If the system prompt is massive, checks if we've already cached it.
        If not, uploads it to the provider and stores the pointer.
        Returns the cache_name (pointer string) or None if it's too short.
        """
        if not system_prompt or len(system_prompt) < MIN_CONTEXT_LENGTH:
            return None
            
        content_hash = self._hash_content(system_prompt)
        
        # 1. Check local dictionary (fast pointer lookup)
        if content_hash in self._cache_pointers:
            cache_name = self._cache_pointers[content_hash]
            logger.info(f"[CONTEXT CACHE] Cache hit for hash {content_hash[:8]}. Reusing pointer: {cache_name}")
            return cache_name
            
        # 2. If not found, upload to provider's KV Cache
        logger.info(f"[CONTEXT CACHE] Massive prompt detected ({len(system_prompt)} chars). Uploading to provider KV Cache...")
        t0 = time.monotonic()
        
        if settings.USE_MOCK_LLM:
            time.sleep(1.0) # simulate upload latency
            fake_cache_name = f"cachedContents/mock_{content_hash[:8]}"
            self._cache_pointers[content_hash] = fake_cache_name
            logger.info(f"[CONTEXT CACHE] (MOCK) Cached successfully as {fake_cache_name}")
            return fake_cache_name
            
        try:
            # Note: Gemini Context Caching typically requires specific model versions like gemini-1.5-pro-001
            # We map generic aliases to specific versions that support caching
            cache_model = "models/gemini-1.5-pro-001" if "pro" in model_name.lower() else "models/gemini-1.5-flash-001"
            
            cached_content = self.client.caches.create(
                model=cache_model,
                contents=[system_prompt],
                config=types.CreateCachedContentConfig(
                    display_name=f"Cerberus-AutoCache-{content_hash[:8]}",
                    system_instruction="You are an AI assistant using a cached knowledge base.",
                    ttl="1h", # Cache expires in 1 hour to save costs
                )
            )
            cache_name = cached_content.name
            self._cache_pointers[content_hash] = cache_name
            elapsed = (time.monotonic() - t0) * 1000
            logger.info(f"[CONTEXT CACHE] Successfully created KV Cache in {elapsed:.0f}ms. Pointer: {cache_name}")
            return cache_name
            
        except Exception as e:
            logger.error(f"[CONTEXT CACHE] Failed to create remote context cache: {e}")
            return None

context_cache_manager = ContextCacheManager()
