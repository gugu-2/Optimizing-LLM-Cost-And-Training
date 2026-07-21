"""
Cerberus Flywheel — LLM-as-a-Judge Evaluator
=============================================
Evaluates historical LLM responses and scores them for quality.
High-scoring responses (e.g. > 0.8) are eligible for fine-tuning extraction.
"""
import os
import json
import logging
from typing import Any

from google import genai
from google.genai import types
from pydantic import BaseModel, Field

from app.core.config import settings
from app.flywheel.logger import _log_store, RequestLog
from app.db.database import db

logger = logging.getLogger("cerberus.flywheel.judge")

# We use Flash as a fast, cheap judge
_JUDGE_MODEL = "gemini-2.5-flash"
client = genai.Client(api_key=settings.GEMINI_API_KEY)

class EvaluationResult(BaseModel):
    score: float = Field(description="A score from 0.0 to 1.0 representing correctness and helpfulness.")
    reasoning: str = Field(description="A short explanation of why this score was given.")

async def evaluate_interaction(prompt: str, response: str) -> EvaluationResult:
    """Uses the LLM to grade a prompt-response pair."""
    system_instruction = (
        "You are an impartial expert evaluator. Your task is to evaluate the quality "
        "of an AI assistant's response to a user's prompt.\n"
        "Score the response from 0.0 to 1.0 where 1.0 is a perfect, extremely helpful, "
        "and flawlessly accurate answer, and 0.0 is completely wrong or unhelpful.\n"
        "Return the result as JSON."
    )
    
    user_content = f"USER PROMPT:\n{prompt}\n\nAI RESPONSE:\n{response}"
    
    if settings.USE_MOCK_LLM:
        # Mock logic
        score = 0.9 if "complex" not in prompt.lower() else 0.4
        return EvaluationResult(
            score=score, 
            reasoning="Mock evaluation logic applied."
        )
        
    try:
        res = client.models.generate_content(
            model=_JUDGE_MODEL,
            contents=user_content,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.0, # Deterministic grading
                response_mime_type="application/json",
                response_schema=EvaluationResult,
            )
        )
        data = json.loads(res.text)
        return EvaluationResult(**data)
    except Exception as e:
        logger.error("Judge evaluation failed: %s", e)
        return EvaluationResult(score=0.0, reasoning=f"Evaluation Error: {e}")

async def judge_pending_logs():
    """Scans for logs without a judge_score and evaluates them."""
    if settings.USE_MOCK_CACHE:
        # Operating on in-memory store
        pending = [log for log in _log_store if log.judge_score is None and log.cache_source == "llm"]
        logger.info(f"Found {len(pending)} pending logs in memory to judge.")
        
        for log in pending:
            logger.info(f"Judging request: {log.request_id}...")
            result = await evaluate_interaction(log.prompt, log.response_text)
            log.judge_score = result.score
            log.metadata["judge_reasoning"] = result.reasoning
            logger.info(f"Judged {log.request_id} -> Score: {result.score}")
    else:
        # Operating on PostgreSQL DB
        logger.info("Checking PostgreSQL DB for pending logs to judge...")
        await db.connect()
        # Find responses that do NOT have a corresponding judge_scores entry
        query = """
            SELECT r.id as response_id, req.request_id, req.original_prompt as prompt, r.response_text
            FROM responses r
            JOIN requests req ON r.request_id = req.id
            LEFT JOIN judge_scores j ON r.id = j.response_id
            WHERE j.id IS NULL AND r.cache_source = 'llm'
            LIMIT 50
        """
        pending_rows = await db.fetch(query)
        logger.info(f"Found {len(pending_rows)} pending logs in DB to judge.")
        
        for row in pending_rows:
            logger.info(f"Judging DB request: {row['request_id']}...")
            result = await evaluate_interaction(row["prompt"], row["response_text"])
            
            # Insert into judge_scores table
            insert_q = """
                INSERT INTO judge_scores (response_id, judge_model, overall_score, helpfulness, correctness, reasoning)
                VALUES ($1, $2, $3, $4, $5, $6)
            """
            await db.execute(insert_q, row["response_id"], _JUDGE_MODEL, result.score, result.score, result.score, result.reasoning)
            logger.info(f"Judged {row['request_id']} -> Score: {result.score}")
            
        await db.disconnect()

if __name__ == "__main__":
    import asyncio
    logging.basicConfig(level=logging.INFO)
    asyncio.run(judge_pending_logs())
