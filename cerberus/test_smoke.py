"""
Quick smoke-test script for Cerberus gateway.
Run this AFTER starting the server with:
   .\\venv\\Scripts\\uvicorn.exe app.main:app --reload

This script sends 5 requests, then checks that the second identical
request is served from cache (not LLM).
"""
import asyncio
import httpx
import time
import json

BASE_URL = "http://localhost:8001"
API_KEY  = "cerberus-demo-key"
HEADERS  = {"Authorization": f"Bearer {API_KEY}"}


async def ask(client: httpx.AsyncClient, question: str, label: str = "") -> dict:
    payload = {
        "model": "gpt-4",
        "messages": [{"role": "user", "content": question}]
    }
    t0 = time.monotonic()
    r = await client.post(f"{BASE_URL}/v1/chat/completions", json=payload, headers=HEADERS, timeout=60)
    latency = (time.monotonic() - t0) * 1000
    data = r.json()
    source = data.get("cerberus", {}).get("cache_source", "unknown")
    sim    = data.get("cerberus", {}).get("similarity", 0)
    print(f"  [{label or question[:40]!r:40}]  source={source:8}  sim={sim:.3f}  latency={latency:6.0f}ms")
    return data


async def main():
    print("\n[CERBERUS] Gateway Smoke Test\n" + "="*55)

    async with httpx.AsyncClient() as client:

        # ── Health check ──────────────────────────────────────────
        print("\n[1] Health check")
        r = await client.get(f"{BASE_URL}/v1/health")
        print("   ", json.dumps(r.json(), indent=2))

        # ── Test 1: First request (cache miss → LLM) ──────────────
        print("\n[2] First request -> should be LLM miss")
        q1 = "Explain what Kubernetes is in 2 sentences."
        await ask(client, q1, "Q1-first-call")

        # ── Test 2: Identical request (exact cache hit) ───────────
        print("\n[3] Same exact question -> should be EXACT CACHE hit")
        await ask(client, q1, "Q1-second-call")

        # ── Test 3: Paraphrased (semantic cache hit) ──────────────
        print("\n[4] Paraphrased -> should be SEMANTIC CACHE hit")
        q2 = "What is Kubernetes? Give a brief two-sentence explanation."
        await ask(client, q2, "Q2-paraphrase")

        # ── Test 4: Different question (cache miss) ───────────────
        print("\n[5] New question -> should be LLM miss")
        q3 = "How does Python's GIL work?"
        await ask(client, q3, "Q3-new-question")

        # ── Test 5: Same new question (exact hit) ─────────────────
        print("\n[6] Same new question again -> should be EXACT CACHE hit")
        await ask(client, q3, "Q3-repeat")

        # ── Usage stats ───────────────────────────────────────────
        print("\n[7] Usage stats")
        r = await client.get(f"{BASE_URL}/v1/usage", headers=HEADERS)
        stats = r.json()
        print(f"    Total requests  : {stats['total_requests']}")
        print(f"    Cache hits      : {stats['cache_hits']}")
        print(f"    Cache hit rate  : {stats['cache_hit_rate']}%")
        print(f"    Savings         : ${stats['total_savings_usd']:.4f}")
        print(f"    Avg latency     : {stats['avg_latency_ms']}ms")
        print(f"    Source breakdown: {stats['source_breakdown']}")

    print("\n[DONE] Smoke test complete. Open http://localhost:8001 for the live dashboard.\n")


if __name__ == "__main__":
    asyncio.run(main())
