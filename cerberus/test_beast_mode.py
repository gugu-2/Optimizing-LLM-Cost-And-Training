"""
Beast Mode Features Test Suite.
Verifies Spot-Price Arbitrage, Knowledge Graph Composition, and Federated Cache.
"""
import asyncio
import time
from app.router.arbitrage import arbitrage_engine
from app.cache.knowledge_graph import knowledge_graph
from app.cache.federated import federated_cache

async def run_tests():
    print("\n[CERBERUS] Beast Mode Test Suite")
    print("=======================================================")
    
    # 1. Arbitrage Test
    print("\n[1] Testing Spot-Price Arbitrage Router...")
    model = "llama-3-70b-instruct"
    optimized_model = arbitrage_engine.get_cheapest_provider(model)
    print(f"    Original Request: {model}")
    print(f"    Arbitrage Router Selected: {optimized_model}")
    assert optimized_model.startswith("groq/"), "Failed to find cheapest provider for llama-3-70b-instruct"
    
    # 2. Federated Cache Test
    print("\n[2] Testing Federated Cross-Tenant Cache...")
    tenant_a = "tenant-a-123"
    tenant_b = "tenant-b-456"
    
    # Tenant A opts in and caches a general prompt
    federated_cache.opt_in(tenant_a)
    federated_cache.store(tenant_a, "What is the capital of Mars?", "There is no capital, it's uninhabited.", has_phi=False)
    
    # Tenant B (not opted in) tries to lookup
    assert federated_cache.lookup(tenant_b, "What is the capital of Mars?") is None
    
    # Tenant B opts in and looks up
    federated_cache.opt_in(tenant_b)
    hit = federated_cache.lookup(tenant_b, "What is the capital of Mars?")
    print(f"    Tenant B Cache Hit via Federation: '{hit}'")
    assert hit is not None, "Federated cache failed"
    
    # 3. Knowledge Graph Test
    print("\n[3] Testing Living Knowledge Graph Composition...")
    tenant_c = "tenant-c-789"
    
    # Add scattered knowledge nodes
    knowledge_graph.add_qa_pair(tenant_c, "What is python?", "A programming language.")
    knowledge_graph.add_qa_pair(tenant_c, "What is machine learning?", "Teaching computers using data.")
    
    # Ask a multi-hop question that hits the concepts
    composed = knowledge_graph.try_compose_answer(tenant_c, "How is Python used in machine learning?")
    print(f"\n    Multi-Hop Answer Composed:\n{composed}")
    assert composed is not None, "Knowledge Graph failed to compose answer"
    
    print("\n[DONE] All Beast Mode features working beautifully.")

if __name__ == "__main__":
    asyncio.run(run_tests())
