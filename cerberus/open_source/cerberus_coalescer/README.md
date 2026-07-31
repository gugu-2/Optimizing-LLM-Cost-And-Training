# ⚡ cerberus-coalescer
> Async Request Coalescing & In-Flight LLM Prompt Deduplication Engine.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)

---

## ⚡ Key Features

- **In-Flight Deduplication**: Locks duplicate concurrent requests arriving during viral traffic spikes, executing only 1 upstream LLM API call and fanning out the response to all waiting callers.
- **Slashes Spike Costs by 60-90%**: Prevents thundering herd problems when thousands of users query trending news or breaking topics simultaneously.

---

## 💻 Quickstart

```python
import asyncio
from cerberus_coalescer import RequestCoalescer

coalescer = RequestCoalescer()

async def mock_expensive_llm_call(prompt: str):
    await asyncio.sleep(0.5) # Simulate API latency
    return f"Response to '{prompt}'"

async def user_request(prompt: str):
    # Coalesces identical concurrent prompts into 1 single execution!
    res, was_coalesced = await coalescer.execute(prompt, mock_expensive_llm_call, prompt)
    print(f"Result: {res} | Coalesced: {was_coalesced}")

async def main():
    # 5 concurrent users asking the exact same question at the same time
    await asyncio.gather(
        user_request("What is quantum computing?"),
        user_request("What is quantum computing?"),
        user_request("What is quantum computing?"),
        user_request("What is quantum computing?"),
        user_request("What is quantum computing?"),
    )

asyncio.run(main())
# Output: 1 executed call, 4 coalesced waiters!
```
