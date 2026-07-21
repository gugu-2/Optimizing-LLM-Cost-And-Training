"""
Request Coalescer (In-Flight Deduplication)
Solves the "Thundering Herd" problem for identical concurrent LLM requests.
"""
import asyncio
import hashlib
import logging

logger = logging.getLogger("cerberus.coalescer")

class RequestCoalescer:
    def __init__(self):
        # Maps hash_key -> asyncio.Future
        self._in_flight: dict[str, asyncio.Future] = {}
        # Simple lock to protect the dict
        self._lock = asyncio.Lock()
        
    def _hash(self, tenant_id: str, prompt: str) -> str:
        return hashlib.sha256(f"{tenant_id}:{prompt}".encode()).hexdigest()

    async def get_or_lock(self, tenant_id: str, prompt: str) -> tuple[bool, str | None]:
        """
        Returns (is_duplicate, result_if_duplicate).
        If is_duplicate=False, the caller is the "primary" and must call resolve() later.
        If is_duplicate=True, the caller gets the coalesced result immediately.
        """
        key = self._hash(tenant_id, prompt)
        
        async with self._lock:
            if key in self._in_flight:
                future = self._in_flight[key]
                logger.info(f"[COALESCER] Deduplicated request for tenant {tenant_id}. Waiting for primary...")
            else:
                # We are the primary
                future = asyncio.get_running_loop().create_future()
                self._in_flight[key] = future
                return False, None
                
        # Wait for the primary to resolve the future
        try:
            result = await future
            return True, result
        except Exception as e:
            # If the primary failed, we should probably fall back to normal execution,
            # but for now we just return the error.
            logger.error(f"[COALESCER] Primary request failed: {e}")
            raise

    async def resolve(self, tenant_id: str, prompt: str, result: str):
        """
        Called by the primary request when it gets the final LLM response.
        Wakes up all duplicate requests waiting on this future.
        """
        key = self._hash(tenant_id, prompt)
        
        async with self._lock:
            future = self._in_flight.pop(key, None)
            if future and not future.done():
                future.set_result(result)
                logger.info(f"[COALESCER] Resolved primary request for tenant {tenant_id}. Woke up waiters.")

coalescer = RequestCoalescer()
