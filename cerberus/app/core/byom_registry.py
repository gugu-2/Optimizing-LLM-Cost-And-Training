"""
Bring Your Own Model (BYOM) Registry.
Allows enterprise tenants to register their own private or fine-tuned models.
The router will dynamically route to these private endpoints if requested.
"""
import logging
from typing import Dict, List, Optional
from pydantic import BaseModel

logger = logging.getLogger("cerberus.byom_registry")

class CustomModel(BaseModel):
    model_id: str
    base_model: str
    endpoint_url: str
    status: str = "active"

class BYOMRegistry:
    def __init__(self):
        # Maps tenant_id -> list of CustomModels
        self._registry: Dict[str, List[CustomModel]] = {}

    def register_model(self, tenant_id: str, model_id: str, base_model: str, endpoint_url: str) -> CustomModel:
        if tenant_id not in self._registry:
            self._registry[tenant_id] = []
            
        model = CustomModel(
            model_id=model_id,
            base_model=base_model,
            endpoint_url=endpoint_url
        )
        self._registry[tenant_id].append(model)
        logger.info(f"[BYOM] Registered custom model '{model_id}' for tenant {tenant_id}.")
        return model

    def list_models(self, tenant_id: str) -> List[CustomModel]:
        return self._registry.get(tenant_id, [])
        
    def resolve_endpoint(self, tenant_id: str, requested_model: str) -> Optional[str]:
        """
        If the user requests a custom model, this returns the private endpoint URL.
        """
        models = self._registry.get(tenant_id, [])
        for m in models:
            if m.model_id == requested_model and m.status == "active":
                return m.endpoint_url
        return None

byom_registry = BYOMRegistry()
