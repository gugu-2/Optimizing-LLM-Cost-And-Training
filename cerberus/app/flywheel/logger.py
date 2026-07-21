"""
Cerberus Flywheel — Async Logger
=================================
Fires-and-forgets every request/response into an in-memory log store.
In Phase 1: in-memory list (no Kafka/DB needed to start).
In Phase 2: swap for NATS JetStream publisher.

Every entry logged here feeds:
  - The analytics dashboard
  - The LLM-as-Judge scorer
  - The DPO pair miner
  - The fine-tune trigger
"""
from __future__ import annotations

import asyncio
import logging
import time
import json
import hashlib
from dataclasses import dataclass, field
from typing import Any
from fastapi import WebSocket

logger = logging.getLogger("cerberus.flywheel")

# ──────────────────────────────────────────────────────────────────────
# WebSocket Connection Manager
# ──────────────────────────────────────────────────────────────────────
class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        text = json.dumps(message)
        disconnected = []
        for connection in self.active_connections:
            try:
                await connection.send_text(text)
            except Exception:
                disconnected.append(connection)
        for d in disconnected:
            self.disconnect(d)

ws_manager = ConnectionManager()

from app.db.database import db

# ──────────────────────────────────────────────────────────────────────
# Log entry schema
# ──────────────────────────────────────────────────────────────────────

@dataclass
class RequestLog:
    request_id: str
    tenant_id: str
    prompt: str
    response_text: str
    cache_source: str        # "exact" | "semantic" | "tweak" | "llm"
    similarity: float        # 1.0 for exact, 0.0 for llm miss
    model_used: str
    latency_ms: float
    prompt_tokens: int
    completion_tokens: int
    cost_usd: float
    timestamp: float = field(default_factory=time.time)
    judge_score: float | None = None     # filled in async by Judge
    user_id: str = "anonymous"     # filled in async by Judge
    metadata: dict[str, Any] = field(default_factory=dict)


# ── In-memory fallback (for testing/dashboard) ────────────
_log_store: list[RequestLog] = []
_MAX_STORE = 10_000  # keep last 10k logs in memory


async def get_logs(tenant_id: str | None = None) -> list[RequestLog]:
    if not db.pool:
        # Fallback to in-memory if DB is not connected
        if tenant_id is None:
            return list(_log_store)
        return [l for l in _log_store if l.tenant_id == tenant_id]
        
    query = """
        SELECT req.request_id, req.tenant_id, req.original_prompt as prompt,
               res.response_text, res.cache_source, res.cache_similarity as similarity, 
               res.provider as model_used, res.latency_ms, res.cost_usd,
               EXTRACT(EPOCH FROM res.created_at) as timestamp
        FROM responses res
        JOIN requests req ON res.request_id = req.id
    """
    args = []
    if tenant_id:
        query += " WHERE req.tenant_id = $1"
        args.append(tenant_id)
    query += " ORDER BY res.created_at DESC LIMIT 100"
    
    rows = await db.fetch(query, *args)
    return [
        RequestLog(
            request_id=r["request_id"],
            tenant_id=str(r["tenant_id"]),
            prompt=r["prompt"],
            response_text=r["response_text"],
            cache_source=r["cache_source"],
            similarity=float(r["similarity"]) if r["similarity"] else 0.0,
            model_used=r["model_used"],
            latency_ms=r["latency_ms"],
            prompt_tokens=0,
            completion_tokens=0,
            cost_usd=float(r["cost_usd"]) if r["cost_usd"] else 0.0,
            timestamp=float(r["timestamp"])
        )
        for r in rows
    ]


async def get_stats(tenant_id: str | None = None) -> dict[str, Any]:
    """Compute live stats for the dashboard."""
    if not db.pool:
        # Fallback for dashboard
        return _get_stats_memory(tenant_id)

    query = "SELECT * FROM v_tenant_daily_savings"
    args = []
    if tenant_id:
        query += " WHERE tenant_id = $1"
        args.append(tenant_id)
        
    rows = await db.fetch(query, *args)
    if not rows:
        return _get_stats_memory(tenant_id)
        
    total_reqs = sum(r["total_requests"] for r in rows)
    total_hits = sum(r["cache_hits"] for r in rows)
    total_savings = sum(r["estimated_savings_usd"] for r in rows)
    
    lat_query = "SELECT AVG(latency_ms) as avg_lat FROM responses"
    lat_args = [tenant_id] if tenant_id else []
    if tenant_id:
        lat_query += " WHERE tenant_id = $1"
    lat_row = await db.fetchrow(lat_query, *lat_args)
    avg_lat = float(lat_row["avg_lat"]) if lat_row and lat_row["avg_lat"] else 0.0

    return {
        "total_requests": total_reqs,
        "cache_hits": total_hits,
        "cache_hit_rate": round((total_hits / total_reqs * 100), 2) if total_reqs else 0.0,
        "total_savings_usd": round(total_savings, 4),
        "avg_latency_ms": round(avg_lat, 1),
        "source_breakdown": {},
    }

def _get_stats_memory(tenant_id: str | None = None) -> dict[str, Any]:
    logs = [l for l in _log_store if (tenant_id is None or l.tenant_id == tenant_id)]
    if not logs:
        return {
            "total_requests": 0, "cache_hits": 0, "cache_hit_rate": 0.0,
            "total_savings_usd": 0.0, "avg_latency_ms": 0.0, "source_breakdown": {},
        }
    total = len(logs)
    hits = [l for l in logs if l.cache_source != "llm"]
    hit_rate = len(hits) / total if total else 0
    BASELINE_COST = 0.01
    savings = sum(BASELINE_COST - l.cost_usd for l in hits)
    source_breakdown = {}
    for log in logs:
        source_breakdown[log.cache_source] = source_breakdown.get(log.cache_source, 0) + 1
    avg_latency = sum(l.latency_ms for l in logs) / total if total else 0
    return {
        "total_requests": total, "cache_hits": len(hits),
        "cache_hit_rate": round(hit_rate * 100, 2), "total_savings_usd": round(max(savings, 0), 4),
        "avg_latency_ms": round(avg_latency, 1), "source_breakdown": source_breakdown,
    }


async def get_tenant_analytics() -> list[dict[str, Any]]:
    """Return stats grouped by tenant for the multi-tenant dashboard."""
    if not db.pool:
        # Fallback for memory store
        tenant_ids = set(l.tenant_id for l in _log_store)
        results = []
        for tid in tenant_ids:
            stats = _get_stats_memory(tid)
            results.append({
                "tenant_id": tid,
                "total_requests": stats["total_requests"],
                "cache_hit_rate": stats["cache_hit_rate"],
                "total_savings_usd": stats["total_savings_usd"]
            })
        return results
        
    query = """
        SELECT 
            tenant_id,
            SUM(total_requests) as total_reqs,
            SUM(cache_hits) as cache_hits,
            SUM(estimated_savings_usd) as savings
        FROM v_tenant_daily_savings
        GROUP BY tenant_id
    """
    rows = await db.fetch(query)
    results = []
    for r in rows:
        tr = r["total_reqs"]
        ch = r["cache_hits"]
        results.append({
            "tenant_id": str(r["tenant_id"]),
            "total_requests": tr,
            "cache_hit_rate": round((ch / tr * 100), 2) if tr else 0.0,
            "total_savings_usd": round(r["savings"], 4) if r["savings"] else 0.0
        })
    return results


# ──────────────────────────────────────────────────────────────────────
# Async logger — non-blocking
# ──────────────────────────────────────────────────────────────────────

async def log_async(entry: RequestLog):
    """
    Fire-and-forget: append to log store and Postgres
    """
    await asyncio.sleep(0)   # yield to event loop immediately
    _log_store.append(entry)
    if len(_log_store) > _MAX_STORE:
        del _log_store[0]
        
    if db.pool:
        try:
            prompt_hash = hashlib.sha256(entry.prompt.encode()).hexdigest()
            # 1. Insert into requests table
            req_id = await db.fetchrow(
                "INSERT INTO requests (tenant_id, request_id, prompt_hash, original_prompt) VALUES ($1, $2, $3, $4) RETURNING id",
                entry.tenant_id, entry.request_id, prompt_hash, entry.prompt
            )
            if req_id:
                # 2. Insert into responses table
                await db.execute(
                    "INSERT INTO responses (request_id, tenant_id, cache_source, cache_similarity, provider, latency_ms, cost_usd, response_text) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)",
                    req_id["id"], entry.tenant_id, entry.cache_source, entry.similarity, entry.model_used, int(entry.latency_ms), entry.cost_usd, entry.response_text
                )
        except Exception as e:
            logger.error(f"Failed to log to DB: {e}")
            
    # Broadcast to live dashboard via WebSocket
    await ws_manager.broadcast({
        "type": "new_request",
        "data": {
            "request_id": entry.request_id,
            "tenant_id": str(entry.tenant_id),
            "prompt": entry.prompt,
            "cache_source": entry.cache_source,
            "latency_ms": round(entry.latency_ms, 2),
            "cost_usd": entry.cost_usd,
            "timestamp": entry.timestamp,
        }
    })
            
    logger.debug(
        "Logged: request_id=%s source=%s latency=%.0fms",
        entry.request_id, entry.cache_source, entry.latency_ms,
    )


def fire_and_forget(entry: RequestLog):
    """Schedule log_async without awaiting it — safe to call from sync context."""
    asyncio.create_task(log_async(entry))

async def get_deep_insights() -> dict[str, Any]:
    total_tokens_processed = sum(l.prompt_tokens + l.completion_tokens for l in _log_store)
    hits = [l for l in _log_store if l.cache_source != "llm"]
    total_tokens_saved = sum(l.prompt_tokens + l.completion_tokens for l in hits)
    
    fingerprints = {}
    for l in _log_store:
        h = hashlib.sha256(l.prompt.encode()).hexdigest()
        if h not in fingerprints:
            fingerprints[h] = {
                "hash": h,
                "prompt": l.prompt[:200] + ("..." if len(l.prompt) > 200 else ""),
                "count": 0,
                "hits": 0,
                "tokens_saved": 0
            }
        fingerprints[h]["count"] += 1
        if l.cache_source != "llm":
            fingerprints[h]["hits"] += 1
            fingerprints[h]["tokens_saved"] += (l.prompt_tokens + l.completion_tokens)
            
    top_prompts = sorted(fingerprints.values(), key=lambda x: x["count"], reverse=True)[:10]
    
    return {
        "token_economy": {
            "total_tokens_processed": total_tokens_processed,
            "total_tokens_saved": total_tokens_saved,
            "savings_percentage": round((total_tokens_saved / total_tokens_processed * 100), 2) if total_tokens_processed else 0.0,
        },
        "top_prompts": top_prompts
    }
