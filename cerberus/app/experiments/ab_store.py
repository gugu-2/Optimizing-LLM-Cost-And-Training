"""
Redis-backed store for A/B Prompt Experiment Results.
"""
from dataclasses import dataclass
from typing import Optional

@dataclass
class PromptVariant:
    id: str
    system_prompt: Optional[str]
    traffic_pct: float

@dataclass
class Experiment:
    id: str
    variants: list[PromptVariant]
    active: bool = True

class ABStore:
    def __init__(self):
        # In prod this is Redis. Using in-memory dicts for the sidecar.
        # tenant_id -> experiment_id -> Experiment
        self._experiments: dict[str, dict[str, Experiment]] = {}
        # Maps (tenant, exp, variant) -> {"thumbs_up": int, "thumbs_down": int}
        self._stats: dict[str, dict[str, int]] = {}
        
    def _stat_key(self, tenant: str, exp: str, variant: str) -> str:
        return f"{tenant}:{exp}:{variant}"

    async def get_experiment(self, tenant_id: str, exp_id: str) -> Experiment | None:
        tenant_exps = self._experiments.get(tenant_id, {})
        return tenant_exps.get(exp_id)

    async def create_experiment(self, tenant_id: str, experiment: Experiment):
        if tenant_id not in self._experiments:
            self._experiments[tenant_id] = {}
        self._experiments[tenant_id][experiment.id] = experiment
        
        # Init stats
        for v in experiment.variants:
            self._stats[self._stat_key(tenant_id, experiment.id, v.id)] = {"thumbs_up": 0, "thumbs_down": 0}

    async def increment_stat(self, tenant_id: str, exp_id: str, variant_id: str, signal: str):
        key = self._stat_key(tenant_id, exp_id, variant_id)
        if key not in self._stats:
            self._stats[key] = {"thumbs_up": 0, "thumbs_down": 0}
            
        if signal in {"thumbs_up", "thumbs_down"}:
            self._stats[key][signal] += 1

    async def get_stats(self, tenant_id: str, exp_id: str) -> dict:
        exp = await self.get_experiment(tenant_id, exp_id)
        if not exp:
            return {}
            
        results = {}
        for v in exp.variants:
            key = self._stat_key(tenant_id, exp_id, v.id)
            results[v.id] = self._stats.get(key, {"thumbs_up": 0, "thumbs_down": 0})
        return results

ab_store = ABStore()
