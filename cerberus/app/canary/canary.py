"""
Canary Deploy Engine
Shadows a percentage of live traffic to a test model and compares quality.
"""
import random
import logging
from dataclasses import dataclass
from typing import Optional

from app.router.llm_router import generate
from app.canary.judge import judge

logger = logging.getLogger("cerberus.canary")

@dataclass
class CanaryConfig:
    canary_model: str
    traffic_percentage: float
    rollback_threshold: float
    active: bool = True

class CanaryEngine:
    def __init__(self):
        # Maps tenant_id -> CanaryConfig
        self._configs: dict[str, CanaryConfig] = {}
        # Stores scores: model -> {"wins": int, "losses": int, "ties": int}
        self._scores: dict[str, dict[str, int]] = {}

    def set_config(self, tenant_id: str, canary_model: str, traffic_pct: float, rollback_threshold: float = 0.15):
        self._configs[tenant_id] = CanaryConfig(canary_model, traffic_pct, rollback_threshold)
        if canary_model not in self._scores:
            self._scores[canary_model] = {"wins": 0, "losses": 0, "ties": 0}
        logger.info(f"[CANARY] Enabled for tenant {tenant_id}: model={canary_model}, traffic={traffic_pct}%")

    def should_shadow(self, tenant_id: str) -> tuple[bool, Optional[str]]:
        config = self._configs.get(tenant_id)
        if not config or not config.active:
            return False, None
            
        roll = random.random() * 100
        if roll < config.traffic_percentage:
            return True, config.canary_model
            
        return False, None

    async def run_shadow(self, prompt: str, system_prompt: Optional[str], primary_response: str, canary_model: str):
        """Run shadow request and judge it asynchronously."""
        try:
            logger.info(f"[CANARY] Shadowing request to {canary_model}...")
            canary_response = await generate(prompt, system_prompt=system_prompt, tenant_model=canary_model)
            
            winner = await judge.compare(prompt, primary_response, canary_response)
            
            if winner == "canary":
                self._scores[canary_model]["wins"] += 1
                logger.info(f"[CANARY] {canary_model} BEAT primary model.")
            elif winner == "primary":
                self._scores[canary_model]["losses"] += 1
                logger.info(f"[CANARY] {canary_model} LOST to primary model.")
            else:
                self._scores[canary_model]["ties"] += 1
                logger.info(f"[CANARY] {canary_model} TIED with primary model.")
                
            self._check_rollback(canary_model)
            
        except Exception as e:
            logger.error(f"[CANARY] Shadow execution failed: {e}")

    def _check_rollback(self, canary_model: str):
        """Auto-rollback if canary is losing by more than the threshold."""
        scores = self._scores.get(canary_model)
        if not scores:
            return
            
        total_decisions = scores["wins"] + scores["losses"]
        if total_decisions < 10:  # Need minimum sample size
            return
            
        win_rate = scores["wins"] / total_decisions
        loss_rate = scores["losses"] / total_decisions
        
        # Check against all tenants using this canary model
        for tenant_id, config in self._configs.items():
            if config.canary_model == canary_model and config.active:
                if loss_rate > config.rollback_threshold:
                    config.active = False
                    logger.error(f"[CANARY] AUTO-ROLLBACK TRIGGERED for {tenant_id} on model {canary_model}! "
                                 f"Loss rate {loss_rate:.1%} exceeded threshold {config.rollback_threshold:.1%}")

    def get_report(self) -> dict:
        return self._scores

canary_engine = CanaryEngine()
