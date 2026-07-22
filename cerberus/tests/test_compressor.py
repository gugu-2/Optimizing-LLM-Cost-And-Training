import asyncio
from app.core.compressor import compressor

async def main():
    print("=== Testing Prompt Compressor ===")
    
    test_prompts = [
        "Please can you kindly explain to me how Kubernetes works? I really need to know right now.",
        "This is a very very long and verbose prompt that I am typing. I want you to make it shorter and better.",
        "Short prompt.",
        "   Whitespace    is    very     bad.   ",
        "Hello! How are you doing today? Can you tell me the time please?!!,,,"
    ]
    
    for idx, p in enumerate(test_prompts):
        compressed = await compressor.compress(p)
        print(f"\n[Test {idx+1}]")
        print(f"Original: {p}")
        print(f"Compressed: {compressed}")
        print("-" * 50)

if __name__ == "__main__":
    asyncio.run(main())
