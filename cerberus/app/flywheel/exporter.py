"""
Cerberus Flywheel — SFT JSONL Exporter
=========================================
Exports highly-scored responses into a `.jsonl` file suitable for Supervised Fine-Tuning (SFT).
Default format: OpenAI ChatML compatible.
{"messages": [{"role": "system", "content": "..."}, {"role": "user", "content": "..."}, {"role": "assistant", "content": "..."}]}
"""
import os
import json
import logging
from datetime import datetime

from app.flywheel.logger import _log_store
from app.db.database import db

logger = logging.getLogger("cerberus.flywheel.exporter")

async def export_high_quality_data(output_dir: str = "exports", threshold: float = 0.8):
    """Finds all logs with judge_score >= threshold and exports them."""
    os.makedirs(output_dir, exist_ok=True)
    
    from app.core.config import settings
    if settings.USE_MOCK_CACHE:
        # In-memory mock
        high_quality = [log for log in _log_store if log.judge_score is not None and log.judge_score >= threshold]
    else:
        logger.info("Checking PostgreSQL DB for high quality logs...")
        
        await db.connect()
        query = """
            SELECT req.original_prompt as prompt, r.response_text
            FROM responses r
            JOIN requests req ON r.request_id = req.id
            JOIN judge_scores j ON r.id = j.response_id
            WHERE j.overall_score >= $1
        """
        rows = await db.fetch(query, threshold)
        await db.disconnect()
        
        # Convert DB rows to mock object for the rest of the function
        class MockLog:
            def __init__(self, prompt, response_text):
                self.prompt = prompt
                self.response_text = response_text
        
        high_quality = [MockLog(row["prompt"], row["response_text"]) for row in rows]
        
    if not high_quality:
        logger.info("No high-quality data found to export.")
        return
        
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = os.path.join(output_dir, f"finetune_data_{timestamp}.jsonl")
    
    with open(filepath, "w", encoding="utf-8") as f:
        for log in high_quality:
            record = {
                "messages": [
                    {"role": "system", "content": "You are a helpful AI assistant."},
                    {"role": "user", "content": log.prompt},
                    {"role": "assistant", "content": log.response_text}
                ]
            }
            f.write(json.dumps(record) + "\n")
            
    logger.info(f"Exported {len(high_quality)} records to {filepath}")
    return filepath

if __name__ == "__main__":
    import asyncio
    logging.basicConfig(level=logging.INFO)
    asyncio.run(export_high_quality_data())
