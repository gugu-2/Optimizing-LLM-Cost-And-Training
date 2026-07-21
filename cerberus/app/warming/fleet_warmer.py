"""
Fleet Warming Scheduler.
Proactively caches anticipated high-traffic queries before peak hours.
"""
import asyncio
import logging
import datetime
from typing import List

from app.router.llm_router import generate
from app.cache.engine import orchestrator
from app.core.tenants import get_tenant_by_api_key

logger = logging.getLogger("cerberus.warmer")

class FleetWarmer:
    def __init__(self):
        self._is_running = False
        # In prod, this would be fetched from a DB or forecasting model
        self._scheduled_campaigns = [
            {
                "time": "08:00", # 8 AM UTC
                "tenant_id": "00000000-0000-0000-0000-000000000000",
                "prompts": [
                    "What are the top news stories today?",
                    "Give me a daily stock market summary.",
                    "What is the weather forecast for New York today?"
                ]
            }
        ]

    async def start(self):
        """Start the background scheduler."""
        if self._is_running:
            return
        self._is_running = True
        asyncio.create_task(self._loop())
        logger.info("[WARMER] Fleet warming scheduler started.")

    def stop(self):
        self._is_running = False

    async def _loop(self):
        while self._is_running:
            now = datetime.datetime.utcnow().strftime("%H:%M")
            for camp in self._scheduled_campaigns:
                if camp["time"] == now:
                    logger.info(f"[WARMER] Triggering scheduled campaign for tenant {camp['tenant_id']} at {now}")
                    asyncio.create_task(self._run_campaign(camp["tenant_id"], camp["prompts"]))
            
            # Check every minute
            await asyncio.sleep(60)

    async def _run_campaign(self, tenant_id: str, prompts: List[str]):
        """Proactively generate and cache responses."""
        # Get tenant config to know their models and cache settings
        # In a real app, we'd lookup by tenant_id directly, but here we can mock it
        from app.core.config import settings
        from app.models.api import TenantConfig
        
        # Mock tenant config for warming
        tenant = TenantConfig(
            tenant_id=tenant_id,
            tier="enterprise",
            rate_limit=1000,
            similarity_threshold=0.92,
            tweak_threshold_low=0.80
        )
        
        for prompt in prompts:
            # Check if already cached
            hit = await orchestrator.lookup(tenant, prompt)
            if hit:
                logger.info(f"[WARMER] Prompt already cached: '{prompt[:30]}...'")
                continue
                
            logger.info(f"[WARMER] Pre-warming prompt: '{prompt[:30]}...'")
            try:
                # Generate
                response_text = await generate(prompt, tenant_model="gemini-1.5-flash")
                # Store
                await orchestrator.store(tenant, prompt, response_text)
            except Exception as e:
                logger.error(f"[WARMER] Failed to pre-warm prompt '{prompt[:30]}...': {e}")
                
            # Sleep briefly to avoid slamming our own rate limits
            await asyncio.sleep(1)

fleet_warmer = FleetWarmer()
