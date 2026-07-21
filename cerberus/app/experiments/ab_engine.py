"""
A/B Testing Engine for System Prompts.
Automatically routes traffic and finds the winning prompt.
"""
import random
import logging
from typing import Optional

from app.experiments.ab_store import ab_store, PromptVariant

logger = logging.getLogger("cerberus.experiments")

class ABEngine:
    async def get_active_experiment_id(self, tenant_id: str) -> Optional[str]:
        # For simplicity, we just look for an experiment named "default"
        exp = await ab_store.get_experiment(tenant_id, "default")
        if exp and exp.active:
            return exp.id
        return None

    async def select_variant(self, tenant_id: str, experiment_id: str) -> PromptVariant:
        """Uses weighted random selection based on traffic split."""
        experiment = await ab_store.get_experiment(tenant_id, experiment_id)
        if not experiment or not experiment.active:
            return PromptVariant(id="control", system_prompt=None, traffic_pct=100.0)
        
        roll = random.random() * 100
        cumulative = 0
        for variant in experiment.variants:
            cumulative += variant.traffic_pct
            if roll <= cumulative:
                return variant
                
        # Fallback to first
        return experiment.variants[0]
    
    async def record_outcome(self, tenant_id: str, experiment_id: str, variant_id: str, signal: str):
        """Records thumbs_up/down signal for statistical tracking."""
        await ab_store.increment_stat(tenant_id, experiment_id, variant_id, signal)
        
        # Check if we have statistical significance to promote winner
        await self._check_significance(tenant_id, experiment_id)

    async def _check_significance(self, tenant_id: str, experiment_id: str):
        """
        Simple heuristic for auto-promotion. 
        In production, this would use a chi-squared or Bayesian test.
        """
        stats = await ab_store.get_stats(tenant_id, experiment_id)
        if not stats:
            return
            
        best_variant = None
        best_win_rate = 0.0
        max_total = 0
        
        for v_id, s in stats.items():
            total = s["thumbs_up"] + s["thumbs_down"]
            if total > 0:
                rate = s["thumbs_up"] / total
                if total > max_total:
                    max_total = total
                if rate > best_win_rate and total >= 50: # need at least 50 ratings
                    best_win_rate = rate
                    best_variant = v_id
                    
        # If a variant has a >80% win rate after 50 votes, declare it the winner
        if best_variant and best_win_rate >= 0.80:
            logger.info(f"[A/B TEST] Winner found for tenant {tenant_id}! Promoting variant: {best_variant}")
            exp = await ab_store.get_experiment(tenant_id, experiment_id)
            if exp:
                exp.active = False # End experiment
                # The winner becomes the new control (mock logic for demo)

ab_engine = ABEngine()
