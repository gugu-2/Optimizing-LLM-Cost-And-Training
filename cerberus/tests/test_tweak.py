import asyncio
import httpx
from termcolor import cprint
import time

API_URL = "http://localhost:8000/v1/chat/completions"
HEADERS = {
    "Authorization": "Bearer cerberus-demo-key",
    "Content-Type": "application/json"
}

async def ask(client: httpx.AsyncClient, prompt: str, label: str):
    payload = {
        "messages": [{"role": "user", "content": prompt}]
    }
    r = await client.post(API_URL, headers=HEADERS, json=payload, timeout=30.0)
    data = r.json()
    
    if r.status_code != 200:
        cprint(f"[{label}] FAILED with {r.status_code}: {data}", "red")
        return
        
    choice = data["choices"][0]
    metadata = data.get("cerberus", {})
    source = metadata.get("cache_source", "unknown")
    sim = metadata.get("similarity", 0.0)
    
    color = "green" if source == "tweak" else "yellow" if source == "exact" else "cyan"
    print(f"[{label:^25}] source={source:<10} sim={sim:.3f}")
    print(f"Response: {choice['message']['content'].strip()[:100]}...\n")

async def main():
    print("\n[CERBERUS] Tweak Engine Test")
    print("=======================================================\n")
    
    async with httpx.AsyncClient() as client:
        # 1. Ask a specific question (LLM miss -> cached)
        q1 = "Write a python function to add three numbers and return the sum."
        await ask(client, q1, "Base Question")
        
        # Give it a few seconds to index in Qdrant async and cool down API rate limits
        print("Waiting 5s for rate limits...")
        time.sleep(5)
        
        # 2. Ask a slightly tweaked question that should hit TweakEngine
        q2 = "Write a python function to multiply three numbers and return the product."
        await ask(client, q2, "Tweaked Question")
        
if __name__ == "__main__":
    asyncio.run(main())
