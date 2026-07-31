import pytest
import asyncio
from cerberus_coalescer import RequestCoalescer

@pytest.mark.asyncio
async def test_coalescing():
    coalescer = RequestCoalescer()
    call_count = 0

    async def worker(prompt: str):
        nonlocal call_count
        call_count += 1
        await asyncio.sleep(0.1)
        return f"Result for {prompt}"

    # Fire 4 concurrent tasks with identical key
    results = await asyncio.gather(
        coalescer.execute("key_123", worker, "key_123"),
        coalescer.execute("key_123", worker, "key_123"),
        coalescer.execute("key_123", worker, "key_123"),
        coalescer.execute("key_123", worker, "key_123"),
    )

    # All 4 callers receive identical result
    for res, was_coalesced in results:
        assert res == "Result for key_123"

    # Only 1 actual worker execution occurred!
    assert call_count == 1
