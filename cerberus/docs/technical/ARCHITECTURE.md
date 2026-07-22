# Cerberus AI Gateway - Architecture & Features

This document outlines the architecture, features, and pipeline of the **Cerberus AI Gateway** following the Phase 1, Phase 2, and Phase 3 major overhauls.

## 1. Why Did We Change the Architecture? (Replacing Qdrant)

The original architecture relied heavily on an external vector database (Qdrant). This introduced massive network latency, moving data between our gateway and the vector DB, completely defeating the purpose of a lightning-fast caching layer.

**The Solution: TurboVec (In-Process SIMD)**
We replaced the external vector database with an in-memory, zero-network-latency semantic cache. TurboVec runs natively in the same memory space as the Python application, allowing semantic similarity searches to happen in sub-milliseconds rather than 50-200ms. By removing Qdrant, we eliminated a huge infrastructure bottleneck, reduced costs, and simplified deployments.

## 2. The 14-Stage Pipeline

Every request that hits the `/v1/chat/completions` endpoint now goes through a rigorous, high-performance pipeline before ever touching an external LLM API (like OpenAI or Gemini).

### Phase 1: Security & Compliance
1. **Compliance Masking (HIPAA/GDPR):** Uses local NLP to redact PII and PHI (like SSNs, emails). Stores a mapping to re-inject the real data after the LLM responds.
2. **Adversarial Immune Memory:** Hashes the prompt and checks it against a shared "immune memory" in O(1) time. If it matches a known Prompt Injection attack, it is blocked instantly.
3. **Semantic Security Honeypot:** Deep inspection of the prompt for jailbreaks. If an attack is detected, the attacker's prompt is silently overridden with a "Honeypot" prompt to trick them into wasting their time.

### Phase 2: Caching, Cost, & Optimization
4. **Prompt Compression:** Extracts the core intent of the prompt to save on LLM token costs.
5. **Prompt A/B Testing:** Injects A/B variant system prompts to automatically test which instructions yield the best user feedback.
6. **Semantic Persona Engine:** Adjusts the system prompt dynamically based on the specific `user_id` making the request.
7. **Budget Oracle (Pre-flight):** Estimates the cost of the prompt in tokens. If a user exceeds their USD budget, they are automatically downgraded to a cheaper model or blocked.
8. **Request Coalescer (Deduplication):** If 100 users ask the same exact question at the exact same millisecond, Cerberus holds 99 of them, fires exactly 1 request to the LLM, and fans the answer out to all 100 users simultaneously.

### Phase 3: The Cache Hit
9. **Zero-Latency Exact Cache:** Checks for a perfect hash match in Redis.
10. **TurboVec Semantic Cache:** Searches for semantically similar questions (e.g., "What is the price of AAPL" vs "How much does Apple stock cost?").
11. **Smart TTL:** Caches static data (like history questions) for 30 days, but highly volatile data (like stock prices) for only 2 minutes.

### Phase 4: Generation & Evaluation
12. **Model Router:** If no cache hits, the request is sent to the target LLM.
13. **Canary Deploy Shadow:** A random percentage of traffic is silently copied and sent to a new "Canary" model. An LLM-as-a-judge compares the Canary's answer against the Production model's answer. If the Canary loses too often, it auto-rollbacks.
14. **Response Quality Gate:** Evaluates the LLM's response for truncated code or obvious hallucinations. If detected, it automatically upgrades to a stronger model (e.g., Flash to Pro) and retries before returning to the user.

*(Finally, PHI is unmasked, and the response is returned to the client!)*

## 3. The 10 Features (How to Use Them)

Here is a breakdown of the 10 futuristic features implemented across the phases:

### Feature 1: Budget Oracle
**What it does:** Prevents runaway LLM bills.
**How to use it:** Set a budget for a tenant via `PUT /v1/billing/budget` passing `daily_usd` and `on_exceeded` (e.g. "reject" or "downgrade").

### Feature 2: Request Coalescer
**What it does:** In-flight request deduplication. Massively reduces latency and cost during viral traffic spikes.
**How to use it:** It works automatically on all non-streaming `/v1/chat/completions` requests. 

### Feature 3: Smart TTL
**What it does:** Automatically assigns different cache lifespans based on the "volatility" of the prompt.
**How to use it:** Automatic. Ask for a stock price, it caches for 120s. Ask for the capital of France, it caches for 30 days.

### Feature 4: Canary Deploy Engine
**What it does:** Safely tests new models in production by shadowing traffic.
**How to use it:** Use `PUT /v1/canary/config` to set `canary_model` (e.g. "gemini-1.5-pro") and `traffic_percentage` (e.g. 10.0). Check the win/loss stats at `GET /v1/canary/report`.

### Feature 5: Prompt A/B Testing
**What it does:** Statistically proves which system prompt is better.
**How to use it:** Use `POST /v1/experiments/create` with a list of variants. Users clicking "thumbs_up" or "thumbs_down" (via `POST /v1/feedback`) will drive the stats. View results at `GET /v1/experiments/results`.

### Feature 6: Response Quality Gate
**What it does:** Prevents bad LLM responses from reaching the user.
**How to use it:** Automatic. If an LLM response is truncated, Cerberus throws it away, upgrades to a better model, and retries.

### Feature 7: Adversarial Immune Memory
**What it does:** Creates a herd immunity against prompt injection attacks.
**How to use it:** Automatic. When the LLM Security Guard detects a jailbreak, the signature is saved. Future requests with that signature are blocked instantly (O(1) time).

### Feature 8: Semantic Persona Engine
**What it does:** Tailors responses to individual users.
**How to use it:** Use `PUT /v1/persona` to set a user's `persona_desc`. Pass `"user": "user_123"` in your `/v1/chat/completions` request.

### Feature 9: Fleet Warming Scheduler
**What it does:** Pre-caches answers before traffic spikes.
**How to use it:** Configured in `app/warming/fleet_warmer.py`. Set specific prompts to automatically generate and cache at scheduled times (e.g., pre-cache daily news summary at 8 AM).

### Feature 10: Compliance Mode (HIPAA/GDPR)
**What it does:** Keeps your company out of jail by masking PII/PHI.
**How to use it:** Use `PUT /v1/compliance/config` to enable `hipaa_enabled` (masking) and `soc2_audit_enabled` (audit logging). Use `POST /v1/compliance/forget` for GDPR right-to-be-forgotten requests.

## 4. API Quickstart

Cerberus is fully compatible with the OpenAI API specification. You can use the standard OpenAI Python/JS SDKs by just pointing the `base_url` to Cerberus.

```python
from openai import OpenAI

client = OpenAI(
    base_url="http://localhost:8001/v1",
    api_key="cerberus-demo-key"
)

response = client.chat.completions.create(
    model="gemini-1.5-flash",
    messages=[{"role": "user", "content": "Hello Cerberus!"}],
    user="user_123" # Triggers the Persona engine
)

print(response.choices[0].message.content)
```

**Custom Endpoints:**
- `GET /v1/health`
- `GET /v1/dashboard/stats`
- `PUT /v1/billing/budget`
- `GET /v1/canary/report`
- `POST /v1/feedback`

## 5. Review of the Codebase (Architecture Check)
The transition away from Qdrant into the 14-stage pipeline is entirely structurally sound. 
The system relies on FastAPI, async I/O, background tasks (`asyncio.create_task`), and the local TurboVec store, which perfectly aligns with the goal of an ultra-low latency, high-throughput gateway. 
All middleware layers are executed properly in `app.main.py`. The error handling ensures that if an advanced feature (like Canary) fails, it doesn't break the main LLM response flow (handled via `fire_and_forget`).
