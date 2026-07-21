"""
Redis-backed ledger for tracking per-tenant API spend in real-time.
"""
from dataclasses import dataclass
import datetime

@dataclass
class BudgetConfig:
    daily_usd: float
    on_exceeded: str  # "reject" | "downgrade_model" | "cache_only"

class BudgetStore:
    def __init__(self):
        # In a real cluster, this uses Redis INCRBYFLOAT. 
        # For our python sidecar, an in-memory dict works fine for demonstration.
        self._configs: dict[str, BudgetConfig] = {}
        self._daily_spend: dict[str, float] = {}
        self._last_reset: dict[str, str] = {}  # YYYY-MM-DD
        
    def _get_today_str(self) -> str:
        return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")

    def _reset_if_needed(self, tenant_id: str):
        today = self._get_today_str()
        if self._last_reset.get(tenant_id) != today:
            self._daily_spend[tenant_id] = 0.0
            self._last_reset[tenant_id] = today

    async def get_config(self, tenant_id: str) -> BudgetConfig | None:
        """Fetch budget configuration for the tenant."""
        return self._configs.get(tenant_id)

    async def set_config(self, tenant_id: str, daily_usd: float, on_exceeded: str = "reject"):
        self._configs[tenant_id] = BudgetConfig(daily_usd, on_exceeded)

    async def get_daily_spend(self, tenant_id: str) -> float:
        """Get total USD spent today."""
        self._reset_if_needed(tenant_id)
        return self._daily_spend.get(tenant_id, 0.0)

    async def increment_daily(self, tenant_id: str, cost_usd: float):
        """Add to today's spend."""
        self._reset_if_needed(tenant_id)
        current = self._daily_spend.get(tenant_id, 0.0)
        self._daily_spend[tenant_id] = current + cost_usd

budget_store = BudgetStore()
