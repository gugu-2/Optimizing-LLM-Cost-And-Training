import asyncio
import httpx
import time

async def test_context_caching():
    print("Testing Auto-Context Caching (Gateway KV Cache Proxy)...")
    
    # Generate a massive system prompt (approx 35,000 characters)
    # This will easily exceed the 32,000 character threshold
    huge_system_prompt = "You are a helpful AI assistant. " * 1200
    print(f"Generated massive system prompt of length: {len(huge_system_prompt)}")
    
    headers = {
        "Authorization": "Bearer cerberus-demo-key"
    }
    
    payload = {
        "model": "gemini-2.5-flash",
        "messages": [
            {"role": "system", "content": huge_system_prompt},
            {"role": "user", "content": "What is the capital of France?"}
        ]
    }
    
    async with httpx.AsyncClient() as client:
        # Request 1: Should trigger Context Upload (MOCK Upload is 1 second)
        print("\n--- Request 1 (Uploads Context) ---")
        t0 = time.time()
        resp1 = await client.post("http://127.0.0.1:8001/v1/chat/completions", json=payload, headers=headers, timeout=15.0)
        elapsed1 = time.time() - t0
        print(f"Status: {resp1.status_code}")
        print(f"Time Taken: {elapsed1:.2f} seconds")
        if resp1.status_code == 200:
             print(f"Response: {resp1.json()['choices'][0]['message']['content'][:50]}...")
             
        # Request 2: Should hit Cache Pointer (MOCK generation is 0.5s, upload skipped)
        # We change the user prompt so it bypasses Exact Cache, but keeps the same system prompt
        payload["messages"][1]["content"] = "What is the capital of Germany?"
        print("\n--- Request 2 (Uses Cached Pointer) ---")
        t0 = time.time()
        resp2 = await client.post("http://127.0.0.1:8001/v1/chat/completions", json=payload, headers=headers, timeout=15.0)
        elapsed2 = time.time() - t0
        print(f"Status: {resp2.status_code}")
        print(f"Time Taken: {elapsed2:.2f} seconds")
        if resp2.status_code == 200:
             print(f"Response: {resp2.json()['choices'][0]['message']['content'][:50]}...")
             
        if elapsed2 < elapsed1:
            print("\n✅ SUCCESS: Second request was faster, proving KV Cache reuse!")
        else:
            print("\n❌ FAILURE: Second request was not faster.")

if __name__ == "__main__":
    asyncio.run(test_context_caching())
