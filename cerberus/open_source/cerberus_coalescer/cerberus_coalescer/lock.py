import asyncio
import hashlib
from typing import Callable, Any, Tuple, Dict

class RequestCoalescer:
    """Async lock engine for coalescing concurrent duplicate requests."""

    def __init__(self):
        self._in_flight: Dict[str, asyncio.Future] = {}
        self._execution_counts: Dict[str, int] = {}

    def _hash_prompt(self, prompt: str) -> str:
        return hashlib.sha256(prompt.encode()).hexdigest()

    async def execute(self, key: str, func: Callable, *args, **kwargs) -> Tuple[Any, bool]:
        req_hash = self._hash_prompt(key)

        # If already in flight, wait for the primary future to resolve
        if req_hash in self._in_flight:
            result = await self._in_flight[req_hash]
            return result, True

        # Primary caller: create future and execute
        loop = asyncio.get_running_loop()
        future = loop.create_future()
        self._in_flight[req_hash] = future
        self._execution_counts[req_hash] = self._execution_counts.get(req_hash, 0) + 1

        try:
            if asyncio.iscoroutinefunction(func):
                res = await func(*args, **kwargs)
            else:
                res = func(*args, **kwargs)

            future.set_result(res)
            return res, False
        except Exception as e:
            future.set_exception(e)
            raise e
        finally:
            self._in_flight.pop(req_hash, None)
