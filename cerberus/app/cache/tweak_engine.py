"""
Cerberus TweakEngine — updated to use google-generativeai directly.
This is imported by engine.py when doing partial-match cache tweaks.
"""
from __future__ import annotations

import logging
import asyncio

logger = logging.getLogger("cerberus.tweak")


class TweakEngine:
    """
    Uses the cheap Gemini Flash model to minimally edit a cached
    response to fit a new (but similar) user prompt.

    Cost: ~10x cheaper than a full generation.
    Triggered when: tweak_threshold_low <= similarity < similarity_threshold
    """

    def __init__(self, model_name: str = "gemini-2.5-flash"):
        self._model_name = model_name
        self._client = None

    def _get_client(self):
        if self._client is None:
            from google import genai
            from app.core.config import settings
            self._client = genai.Client(api_key=settings.GEMINI_API_KEY)
        return self._client

    async def tweak(
        self,
        original_prompt: str,
        cached_response: str,
        new_prompt: str,
        similarity: float,
    ) -> str:
        tweak_prompt = (
            "You are a precise, minimal editor.\n"
            "Below is a DRAFT answer written for a slightly different question.\n"
            "Your ONLY job: make the smallest possible edits to the DRAFT "
            "so it correctly answers the NEW QUESTION.\n"
            "Do NOT rewrite from scratch. Change only what must change.\n\n"
            f"NEW QUESTION:\n{new_prompt}\n\n"
            f"DRAFT (similarity to new question: {similarity:.0%}):\n"
            f"{cached_response}\n\n"
            "Return only the edited answer, no explanation."
        )

        loop = asyncio.get_running_loop()
        client = self._get_client()

        try:
            from google.genai import types
            config = types.GenerateContentConfig(
                temperature=0.2,
                max_output_tokens=2048,
            )
            response = await loop.run_in_executor(
                None, 
                lambda: client.models.generate_content(
                    model=self._model_name,
                    contents=tweak_prompt,
                    config=config,
                )
            )
            return response.text.strip()
        except Exception as e:
            logger.error("TweakEngine error: %s — returning cached response as-is", e)
            return cached_response
