import asyncio
import time
from app.core.speculator import speculator

async def test_speculator():
    print("Testing Speculative Pre-Fetching (Phase 9)...")
    
    tenant_id = "test-tenant-id"
    prompt = "How do I reverse a string in Python?"
    response = "You can reverse a string in Python using slicing: `my_string[::-1]`."
    
    # Trigger the fire-and-forget speculation
    speculator.trigger_speculation(tenant_id, prompt, response)
    
    # Wait for the background task to complete
    print("Waiting 5 seconds for Speculator to guess and generate in the background...")
    await asyncio.sleep(5)
    
    task = speculator.active_speculations.get(tenant_id)
    if task and task.done():
        if task.exception():
            print(f"\n❌ FAILURE: Speculator threw an exception: {task.exception()}")
        else:
            print("\n✅ SUCCESS: Speculator guessed the next question and successfully completed its background run!")
    else:
        print("\n❌ FAILURE: Task did not complete or was not registered.")

if __name__ == "__main__":
    asyncio.run(test_speculator())
