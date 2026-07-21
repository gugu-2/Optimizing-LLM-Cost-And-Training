"""
Cerberus In-Memory Tenant Store
================================
Manages tenant configurations and API key authentication.
Uses an in-memory dict (no DB required for Phase 1 dev).
"""
from __future__ import annotations

import secrets
import hashlib
import json
from typing import Optional
from app.cache.engine import TenantConfig
from app.core.config import settings
from app.db.database import db

# ── In-memory store ───────────────────────────────────────────────────

# Format: { hashed_key: TenantConfig }
_key_to_tenant: dict[str, TenantConfig] = {}

# Bootstrap: create a default "demo" tenant on startup
def _bootstrap_default_tenant():
    tenant = TenantConfig(
        tenant_id="00000000-0000-0000-0000-000000000000",
        similarity_threshold=settings.DEFAULT_SIMILARITY_THRESHOLD,
        tweak_threshold_low=settings.TWEAK_THRESHOLD_LOW,
        tier="pro",
        rate_limit_rpm=settings.DEFAULT_RATE_LIMIT_RPM,
    )
    # key is "cerberus-demo-key"
    raw_key = "cerberus-demo-key"
    hashed = hashlib.sha256(raw_key.encode()).hexdigest()
    _key_to_tenant[hashed] = tenant
    return raw_key, tenant


_DEFAULT_KEY, _DEFAULT_TENANT = _bootstrap_default_tenant()


def get_tenant_by_api_key(api_key: str) -> Optional[TenantConfig]:
    """Validate an API key and return its tenant config, or None if invalid."""
    hashed = hashlib.sha256(api_key.encode()).hexdigest()
    # Mock fallback always checked first for speed, or if DB is offline
    if hashed in _key_to_tenant:
        return _key_to_tenant[hashed]
    return None

async def get_tenant_by_api_key_async(api_key: str) -> Optional[TenantConfig]:
    hashed = hashlib.sha256(api_key.encode()).hexdigest()
    if hashed in _key_to_tenant:
        return _key_to_tenant[hashed]
        
    if db.pool:
        row = await db.fetchrow("SELECT t.id, t.tier, t.settings FROM api_keys k JOIN tenants t ON k.tenant_id = t.id WHERE k.key_hash = $1 AND k.is_active = TRUE", hashed)
        if row:
            settings_obj = json.loads(row["settings"]) if row["settings"] else {}
            tenant = TenantConfig(
                tenant_id=str(row["id"]),
                tier=row["tier"],
                similarity_threshold=settings_obj.get("similarity_threshold", settings.DEFAULT_SIMILARITY_THRESHOLD),
                tweak_threshold_low=settings.TWEAK_THRESHOLD_LOW,
            )
            _key_to_tenant[hashed] = tenant
            return tenant
    return None


async def register_tenant(
    tenant_id: str,
    raw_api_key: str,
    tier: str = "free",
    similarity_threshold: float | None = None,
) -> TenantConfig:
    """Register a new tenant and associate an API key with it."""
    tenant = TenantConfig(
        tenant_id=tenant_id,
        similarity_threshold=similarity_threshold or settings.DEFAULT_SIMILARITY_THRESHOLD,
        tweak_threshold_low=settings.TWEAK_THRESHOLD_LOW,
        tier=tier,
    )
    hashed = hashlib.sha256(raw_api_key.encode()).hexdigest()
    _key_to_tenant[hashed] = tenant
    
    if db.pool:
        settings_json = json.dumps({"similarity_threshold": tenant.similarity_threshold})
        await db.execute(
            "INSERT INTO tenants (id, name, tier, settings) VALUES ($1, $2, $3, $4) ON CONFLICT (id) DO NOTHING",
            tenant_id, f"Tenant {tenant_id[:8]}", tier, settings_json
        )
        await db.execute(
            "INSERT INTO api_keys (tenant_id, key_hash) VALUES ($1, $2) ON CONFLICT (key_hash) DO NOTHING",
            tenant_id, hashed
        )
        
    return tenant

async def get_all_tenants() -> list[dict]:
    if db.pool:
        rows = await db.fetch("SELECT id, name, tier, settings FROM tenants")
        return [{
            "tenant_id": str(r["id"]), 
            "name": r["name"], 
            "tier": r["tier"], 
            "similarity_threshold": (json.loads(r["settings"]) or {}).get("similarity_threshold", settings.DEFAULT_SIMILARITY_THRESHOLD)
        } for r in rows]
    
    # Fallback to memory
    return [{
        "tenant_id": t.tenant_id,
        "name": f"Tenant {t.tenant_id[:8]}",
        "tier": t.tier,
        "similarity_threshold": t.similarity_threshold
    } for t in _key_to_tenant.values()]

async def update_tenant(tenant_id: str, threshold: float):
    # Update in memory
    for t in _key_to_tenant.values():
        if t.tenant_id == tenant_id:
            t.similarity_threshold = threshold
            
    if db.pool:
        settings_json = json.dumps({"similarity_threshold": threshold})
        await db.execute("UPDATE tenants SET settings = $1 WHERE id = $2", settings_json, tenant_id)



def get_default_key() -> str:
    """Return the demo API key for testing."""
    return _DEFAULT_KEY
