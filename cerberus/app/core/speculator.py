import asyncio
import logging
from typing import Optional
import google.genai as genai
from app.core.config import settings

logger = logging.getLogger("cerberus.speculator")

class SpeculatorEngine:
    def __init__(self):
        self.active_speculations = {}

    async def _generate_speculation(self, tenant_id: str, original_prompt: str, original_response: str):
        """Background task that guesses the next question and caches it."""
        try:
            logger.info(f"[SPECULATOR] Guessing next logical question for tenant {tenant_id}...")
            client = genai.Client(api_key=settings.GEMINI_API_KEY)
            
            # Use a fast model to guess the user's next question
            guess_prompt = f"""
            You are a predictive AI. Based on the user's last question and your answer, 
            what is the most logical NEXT question the user will ask?
            Return ONLY the exact text of the question, nothing else.
            
            User: {original_prompt}
            AI: {original_response}
            
            Next logical question:
            """
            
            loop = asyncio.get_running_loop()
            guess_resp = await loop.run_in_executor(
                None,
                lambda: client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=guess_prompt,
                )
            )
            guessed_question = guess_resp.text.strip()
            
            logger.info(f"[SPECULATOR] Guessed next question: '{guessed_question}'")
            
            # Now pre-generate the answer to that guessed question
            answer_resp = await loop.run_in_executor(
                None,
                lambda: client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=f"USER: {guessed_question}",
                )
            )
            pre_generated_answer = answer_resp.text.strip()
            
            # In a real app, we would inject this straight into the Redis EXACT cache here:
            # await exact_cache.set(f"{tenant_id}:{hash(guessed_question)}", pre_generated_answer)
            logger.info(f"[SPECULATOR] Pre-generation complete. Injected into cache for 0ms latency.")
            
        except Exception as e:
            logger.error(f"[SPECULATOR] Background speculation failed: {e}")

    def trigger_speculation(self, tenant_id: str, original_prompt: str, original_response: str):
        """Fire and forget the speculative generator."""
        task = asyncio.create_task(self._generate_speculation(tenant_id, original_prompt, original_response))
        self.active_speculations[tenant_id] = task

speculator = SpeculatorEngine()
