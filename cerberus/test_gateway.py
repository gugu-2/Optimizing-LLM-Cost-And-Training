"""
Test script for the Rust API Gateway
====================================
Tests the routing of requests through the Rust proxy (port 8000)
to the Python backend (port 8001).
"""
import asyncio
import httpx
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("test_gateway")

async def test_gateway():
    logger.info("=== Testing Rust Gateway (Port 8000) ===")
    
    # We use the Cerberus Demo Key which maps to the default tenant
    api_key = "cerberus-demo-key"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": "gpt-4o",
        "messages": [{"role": "user", "content": "What is the capital of France?"}],
        "stream": False
    }

    async with httpx.AsyncClient() as client:
        # Test 1: Missing Auth Header (Should be blocked by Rust immediately)
        logger.info("Test 1: Missing Auth Header")
        res1 = await client.post("http://localhost:8000/v1/chat/completions", json=payload)
        logger.info(f"Status Code: {res1.status_code}")
        if res1.status_code == 401:
            logger.info("Rust successfully blocked unauthorized request!\n")
        else:
            logger.error(f"Unexpected status: {res1.status_code}\n")

        # Test 2: Valid Request through Proxy
        logger.info("Test 2: Valid Request (Proxied to Python)")
        res2 = await client.post(
            "http://localhost:8000/v1/chat/completions", 
            headers=headers, 
            json=payload,
            timeout=10.0
        )
        logger.info(f"Status Code: {res2.status_code}")
        logger.info(f"Response: {res2.text}\n")
        
        # Test 3: Validate Direct Python Access (Port 8001)
        logger.info("Test 3: Direct Python Access (Port 8001)")
        res3 = await client.post(
            "http://localhost:8001/v1/chat/completions", 
            headers=headers, 
            json=payload,
            timeout=10.0
        )
        logger.info(f"Status Code: {res3.status_code}")
        logger.info(f"Response: {res3.text}\n")

if __name__ == "__main__":
    asyncio.run(test_gateway())
