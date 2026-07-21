"""
Federated Cross-Tenant Cache.
Allows tenants to opt-in to a shared cache pool for general knowledge questions.
Only stores non-PII/PHI prompts.
"""
import logging
from typing import Optional, Dict

logger = logging.getLogger("cerberus.federated")

class FederatedCache:
    def __init__(self):
        # Maps hash(prompt) -> response
        self._shared_pool: Dict[int, str] = {}
        # List of tenant IDs opted in
        self._opted_in_tenants = set()

    def opt_in(self, tenant_id: str):
        self._opted_in_tenants.add(tenant_id)

    def opt_out(self, tenant_id: str):
        self._opted_in_tenants.discard(tenant_id)

    def is_opted_in(self, tenant_id: str) -> bool:
        return tenant_id in self._opted_in_tenants

    def lookup(self, tenant_id: str, prompt: str) -> Optional[str]:
        if not self.is_opted_in(tenant_id):
            return None
            
        prompt_hash = hash(prompt)
        if prompt_hash in self._shared_pool:
            logger.info(f"[FEDERATED CACHE] 🌍 Cross-tenant hit for '{prompt[:20]}...'")
            return self._shared_pool[prompt_hash]
            
        return None

    def store(self, tenant_id: str, prompt: str, response: str, has_phi: bool = False):
        if not self.is_opted_in(tenant_id):
            return
            
        if has_phi:
            # Never federate PII/PHI data!
            return
            
        prompt_hash = hash(prompt)
        self._shared_pool[prompt_hash] = response
        logger.info(f"[FEDERATED CACHE] 🌍 Added prompt to shared pool: '{prompt[:20]}...'")

federated_cache = FederatedCache()
