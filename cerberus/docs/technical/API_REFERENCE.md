# API Reference

Cerberus acts as a drop-in replacement for OpenAI's API. This allows you to route traffic through Cerberus without rewriting your startup's codebase.

## Base URL

When running locally, your API base URL is:
`http://localhost:8000/v1` (Rust Gateway) or `http://localhost:8001/v1` (Python Engine)

## Authentication

All endpoints require an Authorization header using a Bearer token. This token acts as your `tenant_id` for Analytics and Cache partitioning.

```http
Authorization: Bearer <your-tenant-api-key>
```
*Note: In development, you can use `cerberus-demo-key`.*

---

## Chat Completions (The Core Gateway)

`POST /v1/chat/completions`

Generates a response for the given chat conversation. Cerberus will automatically apply Prompt Compression, PII Stripping, Cache resolution, MoA Swarms, and LLM Arbitration before returning the payload.

### Request Body
Mirrors the standard OpenAI Chat Completion specification.

```json
{
  "model": "gemini-2.5-pro",
  "messages": [
    {
      "role": "user",
      "content": "Explain how the Python GIL works."
    }
  ],
  "temperature": 0.7,
  "max_tokens": 1000
}
```

### Supported Models
- **Standard API Models:** `gemini-2.5-flash`, `gemini-2.5-pro`, `gpt-4o`, `gpt-4o-mini`, etc.
- **Local/Open Source Models:** Prefix with `os://`. (e.g., `os://llama-3-8b-instruct`). Cerberus will intelligently load balance across your local vLLM instances.

### Response Payload
Cerberus injects a custom `cerberus` metadata object into the standard OpenAI response so your frontend can track caching metrics.

```json
{
  "id": "chatcmpl-12345",
  "object": "chat.completion",
  "model": "cerberus",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "The Global Interpreter Lock (GIL) is a mutex..."
      },
      "finish_reason": "stop"
    }
  ],
  "cerberus": {
    "cache_source": "semantic",
    "similarity": 0.942,
    "latency_ms": 12.4
  }
}
```

---

## LangChain SDK Wrappers

If you use LangChain, Cerberus provides native python integrations:

```python
from app.integrations.langchain import ChatCerberus, CerberusSecurityCallbackHandler
```

- **`ChatCerberus`**: A `BaseChatModel` implementation that points directly to the Gateway.
- **`CerberusSecurityCallbackHandler`**: An event listener that hooks into any LangChain to provide PII redaction, prompt injection blocking, and secret output scanning.

---

## Compliance and GDPR

`DELETE /v1/compliance/forget`

Right to be forgotten endpoint. Wipes a user's data from vector stores, analytics, and cache.

### Request Body
```json
{
  "user_id": "user-12345"
}
```

---

## Health Check

`GET /v1/health`

Returns the operational status of the Cerberus subsystems.

---

## Usage Analytics

`GET /v1/usage`

Returns the aggregate gateway metrics for your specific tenant. This powers the Premium Web Dashboard.

---

## Feedback Loop (Dynamic Thresholds)

`POST /v1/feedback`

Submit human-in-the-loop feedback for a specific request. Cerberus uses a Multi-Armed Bandit (Thompson Sampling) algorithm to dynamically adjust the Semantic Cache similarity threshold (e.g. from 90% to 95%) based on this feedback.
