"""
Test script for Dynamic Threshold Bandit
========================================
Simulates 50 requests with a mix of cache hits/misses and user feedback
to see if the bandit successfully adjusts thresholds.
"""
import asyncio
import logging

from app.core.bandit import bandit
from app.db.database import db

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("test_bandit")

async def run_tests():
    # Connect to DB if available
    await db.connect()
    
    tenant_id = "00000000-0000-0000-0000-000000000000"
    
    logger.info("=== Simulating 20 cache hits (implicit successes) ===")
    for _ in range(20):
        # Request selects a threshold
        t = await bandit.get_threshold(tenant_id)
        # Simulate cache hit => reward 1
        await bandit.record_feedback(tenant_id, t, reward=1)
        
    state = await bandit.get_state(tenant_id)
    logger.info(f"State after 20 successes: {state}")
    
    logger.info("=== Simulating 20 explicit user complaints (thumbs_down) ===")
    for _ in range(20):
        t = await bandit.get_threshold(tenant_id)
        # Simulate thumbs down => reward -1
        await bandit.record_feedback(tenant_id, t, reward=-1)
        
    state = await bandit.get_state(tenant_id)
    logger.info(f"State after complaints: {state}")
    
    logger.info("=== Next 5 selected thresholds (Should be exploring) ===")
    for _ in range(5):
        t = await bandit.get_threshold(tenant_id)
        logger.info(f"Selected Threshold: {t}")
        
    await db.disconnect()

if __name__ == "__main__":
    asyncio.run(run_tests())
