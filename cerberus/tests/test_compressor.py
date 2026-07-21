import asyncio
from app.core.compressor import compressor

async def test_advanced_compression():
    print("Testing Advanced Compression Engine (Phase 5)...")
    
    # 1. JSON Payload Test
    json_payload = """{
        "user_id": "12345",
        "metadata": {
            "session": "abc",
            "unused_key": null,
            "empty_val": null
        },
        "data": [
            1, 2, 3, null, 4
        ]
    }"""
    print("\n--- JSON Compression ---")
    print(f"Original Length: {len(json_payload)} chars")
    compressed_json = await compressor.compress(json_payload)
    print(f"Compressed Length: {len(compressed_json)} chars")
    print(f"Output: {compressed_json}")
    
    # 2. Server Log Test (RTK style)
    server_logs = """
2026-07-18 10:15:30 INFO Server started on port 8080
2026-07-18 10:15:31 [=====>   ] 60% Downloading dependencies...
2026-07-18 10:15:32 [========>] 100% Download complete.
[10:15:33] WARNING Database connection slow. Retrying...
[10:15:34] WARNING Database connection slow. Retrying...
[10:15:35] WARNING Database connection slow. Retrying...
2026-07-18T10:15:36Z ERROR Failed to connect.
    """
    print("\n--- Server Log Compression ---")
    print(f"Original Length: {len(server_logs)} chars")
    compressed_logs = await compressor.compress(server_logs)
    print(f"Compressed Length: {len(compressed_logs)} chars")
    print("Output:")
    print(compressed_logs)
    
    # 3. Source Code Test (CCE style)
    source_code = """
def calculate_total(prices):
    # This function calculates the total price
    # It loops through the prices array
    total = 0
    
    for price in prices:
        // Add price to total
        total += price
        
    return total
"""
    print("\n--- Source Code Compression ---")
    print(f"Original Length: {len(source_code)} chars")
    compressed_code = await compressor.compress(source_code)
    print(f"Compressed Length: {len(compressed_code)} chars")
    print("Output:")
    print(compressed_code)

if __name__ == "__main__":
    asyncio.run(test_advanced_compression())
