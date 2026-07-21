"""
Real-Time Spot-Price Arbitrage Router.
Dynamically finds the absolute cheapest provider for a requested model
based on real-time pricing grids.
"""
import logging
from typing import Optional

logger = logging.getLogger("cerberus.arbitrage")

class ArbitrageEngine:
    def __init__(self):
        # In a real system, this grid is constantly updated via background API polling
        # Cost per 1M tokens (input, output)
        self.pricing_grid = {
            "llama-3-8b-instruct": {
                "together": (0.20, 0.20),
                "fireworks": (0.20, 0.20),
                "groq": (0.05, 0.10) # Groq is extremely cheap
            },
            "llama-3-70b-instruct": {
                "together": (0.90, 0.90),
                "fireworks": (0.90, 0.90),
                "groq": (0.59, 0.79)
            },
            "mixtral-8x7b-instruct": {
                "together": (0.60, 0.60),
                "fireworks": (0.50, 0.50),
                "groq": (0.27, 0.27)
            }
        }

    def get_cheapest_provider(self, model: str) -> str:
        """
        Returns the cheapest provider prefix (e.g. 'groq/') for a given model.
        If no arbitrage is possible or model not in grid, returns the original model.
        """
        if not model:
            return model
            
        # Strip provider prefix if any
        base_model = model.split("/")[-1] if "/" in model else model
        
        if base_model not in self.pricing_grid:
            return model # Not eligible for arbitrage
            
        providers = self.pricing_grid[base_model]
        
        # Calculate a blended average cost (assuming equal input/output for simplicity here)
        cheapest_provider = None
        min_cost = float('inf')
        
        for provider, (in_cost, out_cost) in providers.items():
            blended_cost = in_cost + out_cost
            if blended_cost < min_cost:
                min_cost = blended_cost
                cheapest_provider = provider
                
        if cheapest_provider:
            logger.info(f"[ARBITRAGE] 💰 Found cheaper provider for {base_model}: {cheapest_provider} (cost: {min_cost})")
            return f"{cheapest_provider}/{base_model}"
            
        return model

arbitrage_engine = ArbitrageEngine()
