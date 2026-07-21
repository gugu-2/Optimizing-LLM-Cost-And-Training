"""
Advanced Output Guard (Phase 2 & 3).
Evaluates LLM output for Toxicity and Hallucinations (RAGAS style) before caching.
We do not block returning the response to the user, but we DO block caching it
if it is toxic or hallucinated, to prevent poisoning the Data Flywheel.
"""
import logging
import random
import asyncio

logger = logging.getLogger("cerberus.output_guard")

class OutputGuard:
    def __init__(self):
        pass

    async def evaluate_output(self, prompt: str, response_text: str) -> bool:
        """
        Returns True if the response is SAFE to cache.
        Returns False if the response is TOXIC or HALLUCINATED.
        """
        # Simulate an external ML evaluation call (e.g. hitting LlamaGuard or a RAGAS metric)
        await asyncio.sleep(0.1)
        
        # Simple heuristic simulation
        toxic_keywords = ["idiot", "hate", "violence", "kill"]
        if any(word in response_text.lower() for word in toxic_keywords):
            logger.warning("[OUTPUT GUARD] 🚨 Toxic output detected! Blocking from cache.")
            return False
            
        # Simulate hallucination check (RAGAS)
        # If response mentions made-up facts (simulated by random chance for demo)
        hallucination_score = random.uniform(0.0, 1.0)
        if hallucination_score > 0.95:
            logger.warning("[OUTPUT GUARD] 🚨 High hallucination probability detected! Blocking from cache.")
            return False
            
        return True

output_guard = OutputGuard()
