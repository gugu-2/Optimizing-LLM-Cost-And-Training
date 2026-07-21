"""
Budget Oracle
Pre-flight cost gate to prevent budget overruns.
"""
import logging
from dataclasses import dataclass
from typing import Optional

from app.billing.cost_predictor import cost_predictor
from app.billing.budget_store import budget_store

logger = logging.getLogger("cerberus.billing")

@dataclass
class BudgetDecision:
    action: str  # "allow" | "downgrade" | "cache_only" | "reject"
    model: Optional[str] = None
    estimated_cost: float = 0.0

class BudgetOracle:
    async def check_budget(self, tenant_id: str, prompt: str, model: str) -> BudgetDecision:
        """
        Check if the request is within budget and decide how to route it.
        """
        config = await budget_store.get_config(tenant_id)
        if not config:
            return BudgetDecision(action="allow", model=model)
            
        estimated_cost = cost_predictor.estimate(prompt, model)
        spent_today = await budget_store.get_daily_spend(tenant_id)
        
        if spent_today + estimated_cost > config.daily_usd:
            logger.warning(f"[BUDGET] Tenant {tenant_id} exceeded daily budget! "
                           f"(Spent: ${spent_today:.4f}, Limit: ${config.daily_usd:.4f})")
            
            action = config.on_exceeded
            if action == "downgrade_model":
                fallback_model = "gemini-2.5-flash"
                return BudgetDecision(action="downgrade", model=fallback_model, estimated_cost=0.0)
            elif action == "cache_only":
                return BudgetDecision(action="cache_only", model=None, estimated_cost=0.0)
            else:
                return BudgetDecision(action="reject", model=None, estimated_cost=0.0)
                
        return BudgetDecision(action="allow", model=model, estimated_cost=estimated_cost)
        
    async def record_spend(self, tenant_id: str, cost_usd: float):
        """Record actual spend after LLM call completes."""
        await budget_store.increment_daily(tenant_id, cost_usd)

budget_oracle = BudgetOracle()
