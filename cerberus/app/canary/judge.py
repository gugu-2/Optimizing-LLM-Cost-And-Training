"""
LLM-as-a-Judge for Canary model comparisons.
"""
import logging
from app.router.llm_router import generate

logger = logging.getLogger("cerberus.canary.judge")

class QualityJudge:
    async def compare(self, prompt: str, primary_resp: str, canary_resp: str) -> str:
        """
        Returns 'primary' if primary is better, 'canary' if canary is better,
        or 'tie' if they are about the same.
        Uses gemini-2.5-flash as a fast, cheap judge.
        """
        judge_prompt = f"""
        You are an expert AI quality evaluator.
        Compare these two responses to the user's prompt.
        
        [PROMPT]: {prompt}
        
        [RESPONSE A (Primary)]:
        {primary_resp}
        
        [RESPONSE B (Canary)]:
        {canary_resp}
        
        Which response is better? Consider accuracy, helpfulness, and conciseness.
        Reply with exactly one word: PRIMARY, CANARY, or TIE.
        """
        
        try:
            decision = await generate(prompt=judge_prompt, tenant_model="gemini-2.5-flash")
            decision = decision.strip().upper()
            
            if "PRIMARY" in decision:
                return "primary"
            elif "CANARY" in decision:
                return "canary"
            else:
                return "tie"
        except Exception as e:
            logger.error(f"[JUDGE] Evaluation failed: {e}")
            return "tie"

judge = QualityJudge()
