import asyncio
import httpx
from termcolor import cprint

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
    content = choice["message"]["content"]
    
    import re
    m = re.search(r'\[MOCK RESPONSE from (.*?)\]', content)
    model = m.group(1) if m else "unknown"
    
    color = "green" if "flash" in model else "magenta"
    cprint(f"[{label:^25}] Routed to model: {model:<20}", color)

async def main():
    print("\n[CERBERUS] Advanced Routing Test")
    print("=======================================================\n")
    
    async with httpx.AsyncClient() as client:
        # 1. Simple prompt -> should go to Flash (complexity < 5)
        # Random suffix to avoid cache hits
        import random
        r_suffix = random.randint(1000, 9999)
        import random
        r_suffix = random.randint(1000, 9999)
        q1 = f"What is 2+2? [{r_suffix}]"
        await ask(client, q1, "Simple Request")
        
        # 2. Complex prompt -> should go to Pro (complexity >= 5)
        # Using lots of words, tech terms, and question marks
        filler = " ".join(["context" for _ in range(160)])
        q2 = f"I need you to write a neural network algorithm in Python from scratch. First, explain the architecture. Second, write the code. Finally, explain how backpropagation and gradient descent optimize the tensor weights. Why does recursion matter here? How do we deploy to kubernetes? What is the meaning of life? {filler} [{r_suffix}]"
        await ask(client, q2, "Complex Request")

if __name__ == "__main__":
    asyncio.run(main())
