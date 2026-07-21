"""
Response Quality Gate.
Validates LLM output heuristics and auto-retries with a stronger model if needed.
"""
import logging
from dataclasses import dataclass
import re
from typing import Optional

from app.router.llm_router import generate

logger = logging.getLogger("cerberus.quality")

@dataclass
class QualityResult:
    valid: bool
    reason: Optional[str] = None

class QualityGate:
    def validate(self, prompt: str, response: str, model: str) -> QualityResult:
        """
        Synchronous heuristic validation.
        """
        # 1. Truncated code block detection
        if self._has_truncated_code(response):
            return QualityResult(False, "truncated_code")
            
        # 2. Basic hallucinated URL detection (example heuristic)
        if self._has_obvious_fake_url(response):
            return QualityResult(False, "hallucinated_url")
            
        return QualityResult(True)

    def _has_truncated_code(self, text: str) -> bool:
        # Count markdown code fences
        fences = len(re.findall(r"```", text))
        return fences % 2 != 0

    def _has_obvious_fake_url(self, text: str) -> bool:
        # Heuristic: example.com is fine, but fake endpoints might be caught here.
        # This is just a placeholder for more advanced checks.
        return "example.com/fake-endpoint" in text

    async def auto_retry_with_stronger_model(self, prompt: str, system_prompt: Optional[str], failed_model: str) -> Optional[str]:
        """
        If the primary model fails validation, upgrade to a stronger model.
        """
        # Define a simple escalation path
        escalation = {
            "gemini-2.5-flash": "gemini-2.5-pro",
            "gpt-4o-mini": "gpt-4o",
            "gemini-1.5-flash": "gemini-1.5-pro",
        }
        
        stronger_model = escalation.get(failed_model)
        if not stronger_model:
            logger.warning(f"[QUALITY] No stronger model to escalate to from {failed_model}.")
            return None
            
        logger.warning(f"[QUALITY] Escaping to {stronger_model} due to validation failure.")
        try:
            return await generate(prompt, system_prompt=system_prompt, tenant_model=stronger_model)
        except Exception as e:
            logger.error(f"[QUALITY] Retry with {stronger_model} also failed: {e}")
            return None

quality_gate = QualityGate()
