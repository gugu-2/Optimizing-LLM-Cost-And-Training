"""
Test Cerberus Data Flywheel
===========================
1. Seeds dummy logs into the logger.
2. Runs the LLM Judge.
3. Runs the Exporter to pull out the fine-tuning JSONL.
"""
import os
import asyncio
import logging
from uuid import uuid4

from app.flywheel.logger import _log_store, RequestLog
from app.flywheel.judge import judge_pending_logs
from app.flywheel.exporter import export_high_quality_data

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("test_flywheel")

async def test_flywheel_pipeline():
    logger.info("=== 1. Seeding Data ===")
    # 1 good log
    _log_store.append(RequestLog(
        request_id=str(uuid4()),
        tenant_id="00000000-0000-0000-0000-000000000000",
        prompt="Write a simple python function to add two numbers.",
        response_text="def add(a, b):\n    return a + b",
        cache_source="llm",
        similarity=0.0,
        model_used="gemini-2.5-flash",
        latency_ms=150.0,
        prompt_tokens=10,
        completion_tokens=15,
        cost_usd=0.0001
    ))
    
    # 1 complex bad log
    _log_store.append(RequestLog(
        request_id=str(uuid4()),
        tenant_id="00000000-0000-0000-0000-000000000000",
        prompt="Write a complex python framework for neural network training and validation.",
        response_text="idk lol",
        cache_source="llm",
        similarity=0.0,
        model_used="gemini-2.5-pro",
        latency_ms=2000.0,
        prompt_tokens=15,
        completion_tokens=3,
        cost_usd=0.005
    ))

    logger.info("=== 2. Running Judge ===")
    await judge_pending_logs()
    
    for log in _log_store:
        logger.info(f"Log {log.request_id} -> Score: {log.judge_score} | Reasoning: {log.metadata.get('judge_reasoning')}")

    logger.info("=== 3. Exporting Data ===")
    export_path = await export_high_quality_data(output_dir="exports", threshold=0.8)
    
    if export_path and os.path.exists(export_path):
        logger.info(f"SUCCESS! Exported file found at {export_path}")
        with open(export_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            logger.info(f"Exported Lines: {len(lines)}")
            logger.info(f"Sample JSONL: {lines[0].strip()}")
    else:
        logger.error("FAILED! No file exported.")

if __name__ == "__main__":
    asyncio.run(test_flywheel_pipeline())
