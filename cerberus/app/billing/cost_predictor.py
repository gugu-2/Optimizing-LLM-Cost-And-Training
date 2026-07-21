"""
Token-level cost estimation engine.
Predicts the cost of a prompt *before* the API call is made.
"""

# Hardcoded reference prices per 1k tokens (input)
MODEL_PRICES_INPUT = {
    "gemini-2.5-pro": 0.0035,
    "gemini-2.5-flash": 0.00035,
    "gpt-4o": 0.005,
    "gpt-4o-mini": 0.00015,
}

class CostPredictor:
    def estimate(self, prompt: str, model: str) -> float:
        """
        Estimates the cost (in USD) of sending this prompt to the given model.
        Uses a heuristic token counter (words * 1.3).
        """
        # Very rough heuristic: 1 word ≈ 1.3 tokens
        estimated_tokens = len(prompt.split()) * 1.3
        
        # Fallback to flash pricing if model unknown
        price_per_1k = MODEL_PRICES_INPUT.get(model.lower(), 0.00035)
        
        return (estimated_tokens / 1000.0) * price_per_1k

cost_predictor = CostPredictor()
