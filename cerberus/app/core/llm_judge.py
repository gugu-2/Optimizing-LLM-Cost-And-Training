import logging
import asyncio
import random
from app.flywheel.logger import _log_store

logger = logging.getLogger("cerberus.llm_judge")

# In a real system, you'd make an API call to a fast LLM to score the text.
# To keep this safe, fast, and completely free in this agentic session, we will mock the LLM Judge.
# It simulates an LLM scoring responses based on heuristics like length, keyword matching, etc.

async def evaluate_response(prompt: str, response: str, model_used: str) -> float:
    """Mock LLM Judge returning a score between 1 and 10."""
    await asyncio.sleep(0.5) # Simulate LLM latency
    
    base_score = 7.0
    if len(response) > 500:
        base_score += 1.0
    if "error" in response.lower() or "sorry" in response.lower():
        base_score -= 2.0
        
    # Give the 'pro' models a slight edge in this mock
    if "pro" in model_used:
        base_score += random.uniform(0.5, 1.5)
    else:
        base_score += random.uniform(-0.5, 1.0)
        
    return round(min(max(base_score, 1.0), 10.0), 1)

async def judge_loop():
    """Background task to continuously evaluate un-scored logs."""
    while True:
        try:
            unscored = [l for l in _log_store if getattr(l, 'judge_score', None) is None and l.cache_source == "llm"]
            for log in unscored[:5]: # Batch of 5
                score = await evaluate_response(log.prompt, log.response_text, log.model_used)
                log.judge_score = score
                logger.info(f"Judged request {log.request_id} with score {score}")
        except Exception as e:
            logger.error(f"LLM Judge error: {e}")
        
        await asyncio.sleep(5)

def start_judge():
    asyncio.create_task(judge_loop())

async def get_leaderboard():
    """Aggregate average judge scores per model."""
    model_scores = {}
    for l in _log_store:
        if getattr(l, 'judge_score', None) is not None:
            if l.model_used not in model_scores:
                model_scores[l.model_used] = []
            model_scores[l.model_used].append(l.judge_score)
            
    leaderboard = []
    for model, scores in model_scores.items():
        leaderboard.append({
            "model": model,
            "avg_score": round(sum(scores) / len(scores), 2),
            "evaluations": len(scores)
        })
        
    return sorted(leaderboard, key=lambda x: x["avg_score"], reverse=True)
