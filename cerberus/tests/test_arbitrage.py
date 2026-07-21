import asyncio
from app.router.arbitrage import arbitrage_engine

async def test_arbitrage():
    print("Testing Dynamic Compute Arbitrage (Phase 7)...")
    
    # Simulate a fast model
    arbitrage_engine.record_latency("gemini-2.5-flash", 200.0)
    arbitrage_engine.record_latency("gemini-2.5-flash", 250.0)
    
    # Simulate a slow primary model
    arbitrage_engine.record_latency("gemini-2.5-pro", 1800.0) # Very slow! Max acceptable is 1500
    
    # Select best provider if primary is "gemini-2.5-pro"
    print("\nPrimary: gemini-2.5-pro")
    print(f"Flash Average Latency: {arbitrage_engine.get_average_latency('gemini-2.5-flash')}ms")
    print(f"Pro Average Latency: {arbitrage_engine.get_average_latency('gemini-2.5-pro')}ms")
    
    best = arbitrage_engine.select_best_provider("gemini-2.5-pro", ["gemini-2.5-flash"])
    print(f"Arbitrage Engine Selected: {best}")
    
    if best == "gemini-2.5-flash":
        print("\n✅ SUCCESS: Arbitrage correctly switched to the faster model!")
    else:
        print("\n❌ FAILURE: Arbitrage did not switch to the faster model.")
        
if __name__ == "__main__":
    asyncio.run(test_arbitrage())
