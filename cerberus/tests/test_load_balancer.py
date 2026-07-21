import asyncio
import httpx
from fastapi import FastAPI
import uvicorn
import multiprocessing
import time

def run_mock_server(port: int, model_name: str):
    app = FastAPI()
    
    @app.post("/v1/chat/completions")
    async def chat(request: dict):
        return {
            "choices": [{
                "message": {
                    "content": f"[MOCK OS RESPONSE FROM PORT {port}] Simulated response for {model_name}"
                }
            }]
        }
        
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="error")

async def test_round_robin():
    print("Testing Round-Robin Load Balancer...")
    
    # We will assume Cerberus is running on port 8000.
    # To test the load balancer, we need to send a request requesting the "os://llama-3" model.
    
    headers = {
        "Authorization": "Bearer cerberus-demo-key"
    }
    
    async with httpx.AsyncClient() as client:
        for i in range(5):
            print(f"Sending Request {i+1}...")
            payload = {
                "model": "os://llama-3",
                "messages": [{"role": "user", "content": f"Hello Llama! Unique ID: {i}"}]
            }
            try:
                resp = await client.post("http://127.0.0.1:8001/v1/chat/completions", json=payload, headers=headers, timeout=5.0)
                if resp.status_code == 200:
                    data = resp.json()
                    print(f"SUCCESS: {data['choices'][0]['message']['content']}")
                else:
                    print(f"FAILED (Status {resp.status_code}): {resp.text}")
            except Exception as e:
                print(f"ERROR: {e}")
            await asyncio.sleep(0.5)

if __name__ == "__main__":
    # Start 3 mock GPU servers in background processes
    ports = [9001, 9002, 9003]
    processes = []
    
    for port in ports:
        p = multiprocessing.Process(target=run_mock_server, args=(port, "llama-3"))
        p.start()
        processes.append(p)
        
    time.sleep(2) # wait for servers to start
    
    # Run the test
    asyncio.run(test_round_robin())
    
    # Terminate mock servers
    for p in processes:
        p.terminate()
        p.join()
    print("Test complete.")
