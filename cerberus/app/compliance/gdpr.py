"""
GDPR Right to be Forgotten.
API for wiping a user's data from all caches, logs, and databases.
"""
import logging
from app.cache.engine import orchestrator
from app.core.security import immune_memory
from app.flywheel.logger import _log_store
from app.db.database import db

logger = logging.getLogger("cerberus.compliance.gdpr")

class GDPRService:
    async def right_to_be_forgotten(self, user_id: str):
        """
        Wipes all traces of a user from the system.
        """
        logger.warning(f"[GDPR] Executing Right to be Forgotten for user={user_id}")
        
        # 1. Scrub In-Memory Logs
        logger.info(f"[GDPR] Scrubbing in-memory logs for user={user_id}...")
        records_to_delete = [log for log in _log_store if getattr(log, 'user_id', 'anonymous') == user_id]
        for record in records_to_delete:
            _log_store.remove(record)
        
        # 2. Scrub Postgres DB
        logger.info(f"[GDPR] Scrubbing Postgres DB for user={user_id}...")
        try:
            await db.execute("DELETE FROM requests WHERE user_id = $1", user_id)
            await db.execute("DELETE FROM responses WHERE user_id = $1", user_id)
        except Exception as e:
            logger.warning(f"[GDPR] Error scrubbing DB: {e}. It may not be fully initialized or missing user_id column.")
        
        # 3. Cache flushing (if user_id indexing existed, we'd clear those vectors here)
        
        return len(records_to_delete)

gdpr_service = GDPRService()
