import asyncio
import httpx
import time

async def test_moa():
    print("Testing Mixture-of-Agents Swarm (Phase 8)...")
    
    headers = {
        "Authorization": "Bearer cerberus-demo-key"
    }
    
    long_text = "architecture " * 110
    payload = {
        "messages": [{"role": "user", "content": f"mock moa: Design a highly complex microservices {long_text} for a scalable real-time trading platform considering kubernetes, redis, kafka, postgresql, load balancers, rust, and python."}]
    }
    
    async with httpx.AsyncClient() as client:
        t0 = time.time()
        resp = await client.post("http://127.0.0.1:8001/v1/chat/completions", json=payload, headers=headers, timeout=10.0)
        elapsed = time.time() - t0
        print(f"Status: {resp.status_code}")
        content = resp.json()['choices'][0]['message']['content']
        print(f"Response: {content}")
        
        if "MoA Synthesis Complete" in content:
            print("\n✅ SUCCESS: MoA orchestrator successfully intercepted the complex prompt!")
        else:
            print("\n❌ FAILURE: MoA did not trigger.")

if __name__ == "__main__":
    asyncio.run(test_moa())
