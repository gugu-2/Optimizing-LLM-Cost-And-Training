"""
Dynamic Threshold Controller (Multi-Armed Bandit)
=================================================
Uses Thompson Sampling to dynamically adjust semantic cache similarity thresholds
per-tenant, balancing cache hit rates (cost savings) vs user satisfaction.
"""
import random
import json
import logging
from typing import Dict, Any

from app.core.config import settings
from app.db.database import db

logger = logging.getLogger("cerberus.bandit")

# Default arms (thresholds to explore)
ARMS = [0.80, 0.85, 0.90, 0.95, 0.98]

# In-memory fallback if not using DB
_mock_bandit_state: Dict[str, Dict[str, float]] = {}

def _default_state() -> Dict[str, float]:
    """Initialize alpha=1.0, beta=1.0 for each arm."""
    state = {}
    for arm in ARMS:
        state[f"arm_{arm}_alpha"] = 1.0
        state[f"arm_{arm}_beta"] = 1.0
    return state

class ThresholdBandit:
    async def get_state(self, tenant_id: str) -> Dict[str, float]:
        if settings.USE_MOCK_CACHE or not db.pool:
            if tenant_id not in _mock_bandit_state:
                _mock_bandit_state[tenant_id] = _default_state()
            return _mock_bandit_state[tenant_id]
        
        # PostgreSQL
        query = "SELECT settings FROM tenants WHERE id = $1"
        try:
            row = await db.fetchrow(query, tenant_id)
            if row and row["settings"]:
                settings_dict = json.loads(row["settings"])
                if "bandit_state" in settings_dict:
                    return settings_dict["bandit_state"]
            
            # Initialize if empty
            state = _default_state()
            await self.save_state(tenant_id, state)
            return state
        except Exception as e:
            logger.error(f"Failed to fetch bandit state: {e}")
            return _default_state()

    async def save_state(self, tenant_id: str, state: Dict[str, float]):
        if settings.USE_MOCK_CACHE or not db.pool:
            _mock_bandit_state[tenant_id] = state
            return
            
        try:
            # We merge the bandit_state into the existing JSONB settings
            # Using Postgres jsonb_set or just read-modify-write for simplicity
            query_read = "SELECT settings FROM tenants WHERE id = $1"
            row = await db.fetchrow(query_read, tenant_id)
            current_settings = {}
            if row and row["settings"]:
                current_settings = json.loads(row["settings"])
                
            current_settings["bandit_state"] = state
            
            query_update = "UPDATE tenants SET settings = $1::jsonb WHERE id = $2"
            await db.execute(query_update, json.dumps(current_settings), tenant_id)
        except Exception as e:
            logger.error(f"Failed to save bandit state: {e}")

    async def get_threshold(self, tenant_id: str) -> float:
        """Selects the best threshold using Thompson Sampling."""
        state = await self.get_state(tenant_id)
        
        best_arm = 0.90
        max_theta = -1.0
        
        for arm in ARMS:
            alpha = state.get(f"arm_{arm}_alpha", 1.0)
            beta = state.get(f"arm_{arm}_beta", 1.0)
            
            # Sample from Beta distribution
            theta = random.betavariate(alpha, beta)
            if theta > max_theta:
                max_theta = theta
                best_arm = arm
                
        logger.info(f"Bandit (tenant={tenant_id}) selected arm={best_arm} with theta={max_theta:.3f}")
        return best_arm

    async def record_feedback(self, tenant_id: str, threshold: float, reward: int):
        """
        Updates the bandit state.
        reward = 1 (Success/Cache Hit)
        reward = 0 (Failure/Cache Miss or User Thumbs Down)
        reward = -1 (Correction for delayed thumbs down)
        """
        # Find the closest arm to the given threshold
        closest_arm = min(ARMS, key=lambda x: abs(x - threshold))
        
        state = await self.get_state(tenant_id)
        
        alpha_key = f"arm_{closest_arm}_alpha"
        beta_key = f"arm_{closest_arm}_beta"
        
        if reward == 1:
            state[alpha_key] = state.get(alpha_key, 1.0) + 1.0
        elif reward == 0:
            state[beta_key] = state.get(beta_key, 1.0) + 1.0
        elif reward == -1:
            # Revert a success, add a failure
            state[alpha_key] = max(1.0, state.get(alpha_key, 1.0) - 1.0)
            state[beta_key] = state.get(beta_key, 1.0) + 1.0
            
        await self.save_state(tenant_id, state)
        logger.info(f"Bandit (tenant={tenant_id}) updated arm={closest_arm}: alpha={state[alpha_key]}, beta={state[beta_key]}")

bandit = ThresholdBandit()
