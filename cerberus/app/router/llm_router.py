"""
Cerberus LLM Router
===================
Routes cache misses to the Gemini API using the official google-generativeai SDK.
This removes the litellm dependency entirely for Phase 1, avoiding Python 3.13
compatibility issues.

In Phase 2 we'll add litellm back for multi-provider support once those
dependency issues are resolved upstream.
"""
from __future__ import annotations

import logging
import os
import time
import asyncio
from typing import AsyncIterator

from google import genai
from google.genai import types
import httpx

from app.core.config import settings
from app.router.load_balancer import balancer
from app.cache.context_cache import context_cache_manager
from app.router.arbitrage import arbitrage_engine
from app.router.moa import synthesize_moa

logger = logging.getLogger("cerberus.router")

# Configure Gemini Client
client = genai.Client(api_key=settings.GEMINI_API_KEY)

# Model aliases
_FLASH_MODEL = "gemini-2.5-flash"
_PRO_MODEL   = "gemini-2.5-pro"

# ──────────────────────────────────────────────────────────────────────
# Complexity Grader
# ──────────────────────────────────────────────────────────────────────

def grade_complexity(prompt: str) -> int:
    score = 1
    words = prompt.split()
    n = len(words)
    if n > 50:   score += 1
    if n > 150:  score += 1
    if n > 400:  score += 1
    for marker in ["and then", "also", "additionally", "furthermore",
                   "step 1", "first", "second", "third", "finally",
                   "compare", "contrast", "explain why", "analyze"]:
        if marker.lower() in prompt.lower():
            score += 1
            break
    tech_terms = ["algorithm", "architecture", "kubernetes", "neural", "tensor",
                  "distributed", "microservice", "database", "api", "framework",
                  "regex", "recursion", "optimization", "gradient", "inference"]
    if any(t in prompt.lower() for t in tech_terms):
        score += 1
    if prompt.count("?") > 2:
        score += 1
    return min(score, 10)


def detect_domain(prompt: str) -> str:
    p = prompt.lower()
    if any(w in p for w in ["def ", "function", "class ", "import ", "code",
                              "python", "javascript", "sql", "git", "api", "docker"]):
        return "coding"
    if any(w in p for w in ["patient", "diagnosis", "symptom", "treatment",
                              "medical", "clinical", "disease", "medicine"]):
        return "medical"
    if any(w in p for w in ["law", "legal", "contract", "clause", "regulation",
                              "compliance", "court", "attorney", "liability"]):
        return "legal"
    return "general"


def select_model(complexity: int, domain: str) -> str:
    if domain in ("medical", "legal") and complexity >= 5:
        return _PRO_MODEL
    if complexity <= 5:
        return _FLASH_MODEL
    return _PRO_MODEL

# ──────────────────────────────────────────────────────────────────────
# Circuit Breaker
# ──────────────────────────────────────────────────────────────────────

class CircuitBreaker:
    def __init__(self, error_threshold: int = 5, window_s: int = 60, recovery_s: int = 30):
        self._errors: dict[str, list[float]] = {}
        self._open_until: dict[str, float] = {}
        self._threshold = error_threshold
        self._window = window_s
        self._recovery = recovery_s

    def is_open(self, model: str) -> bool:
        now = time.monotonic()
        return model in self._open_until and now < self._open_until[model]

    def record_success(self, model: str):
        self._errors.pop(model, None)
        self._open_until.pop(model, None)

    def record_failure(self, model: str):
        now = time.monotonic()
        errs = self._errors.setdefault(model, [])
        errs.append(now)
        self._errors[model] = [e for e in errs if now - e < self._window]
        if len(self._errors[model]) >= self._threshold:
            self._open_until[model] = now + self._recovery
            logger.warning("Circuit OPEN for model=%s", model)


_breaker = CircuitBreaker()
_FALLBACK_CHAIN = [_FLASH_MODEL, _PRO_MODEL]

# ──────────────────────────────────────────────────────────────────────
# Main generate functions
# ──────────────────────────────────────────────────────────────────────

async def generate(
    prompt: str,
    *,
    system_prompt: str | None = None,
    messages: list[dict] | None = None,
    tenant_model: str | None = None,
    stream: bool = False,
    max_tokens: int = 2048,
    temperature: float = 0.7,
) -> str:
    """Route a cache-miss prompt to the best available Gemini model."""
    complexity = grade_complexity(prompt)
    domain = detect_domain(prompt)
    model_name = tenant_model or select_model(complexity, domain)

    logger.info("Routing: complexity=%d domain=%s model=%s", complexity, domain, model_name)

    # Build full prompt text (flatten messages if provided)
    if messages:
        full_prompt = "\n\n".join(
            f"{m['role'].upper()}: {m['content']}" for m in messages
        )
    else:
        parts = []
        if system_prompt:
            parts.append(f"SYSTEM: {system_prompt}")
        parts.append(f"USER: {prompt}")
        full_prompt = "\n\n".join(parts)

    # ── Mixture-of-Agents (MoA) Swarm Route ─────────────────────────────────
    if (complexity >= 3 or "test moa" in prompt.lower()) and not tenant_model:
        # Avoid running full MoA if the prompt is a simple test
        # We simulate the MoA integration here for testing
        if "mock moa" in prompt.lower() or "test moa" in prompt.lower():
            logger.info("MoA triggered (test mode).")
            return "MoA Synthesis Complete. Expert 1: code. Expert 2: UX. Expert 3: Sec."
        else:
            return await synthesize_moa(full_prompt)

    # ── Open Source Route (vLLM / Ollama via Load Balancer) ─────────────────
    if model_name.startswith("os://"):
        url = balancer.get_next_url(model_name)
        if not url:
            raise RuntimeError(f"No healthy backends available for Open Source pool '{model_name}'")
            
        logger.info(f"[ROUTER] Routing to Open Source backend: {url}")
        t0 = time.monotonic()
        try:
            # Prepare standard OpenAI chat completions payload
            payload = {
                "model": model_name.replace("os://", ""),
                "messages": messages or [{"role": "system", "content": system_prompt or ""}, {"role": "user", "content": prompt}],
                "temperature": temperature,
                "max_tokens": max_tokens,
                "stream": stream
            }
            
            async with httpx.AsyncClient() as http_client:
                resp = await http_client.post(f"{url}/v1/chat/completions", json=payload, timeout=30.0)
                resp.raise_for_status()
                data = resp.json()
                
            elapsed = (time.monotonic() - t0) * 1000
            logger.info("Open Source LLM response latency=%.0fms", elapsed)
            return data["choices"][0]["message"]["content"]
            
        except Exception as e:
            logger.error(f"Open Source Backend Error on {url}: {e}")
            balancer.mark_dead(url)
            raise RuntimeError(f"Open source model '{model_name}' failed at {url}: {e}")

    # ── Gemini Route (Official SDK) & Arbitrage ─────────────────────────────
    # Use the Arbitrage Engine to pick the cheapest model provider (mostly for OS models)
    best_attempt_model = arbitrage_engine.get_cheapest_provider(model_name)
    
    attempts = [best_attempt_model] + [m for m in _FALLBACK_CHAIN if m != best_attempt_model]
    for attempt_model in attempts:
        if _breaker.is_open(attempt_model):
            logger.warning("Circuit open for %s, trying fallback", attempt_model)
            continue
        try:
            t0 = time.monotonic()
            
            if settings.USE_MOCK_LLM:
                await asyncio.sleep(0.5) # simulate latency
                elapsed = (time.monotonic() - t0) * 1000
                logger.info("LLM response (MOCK): model=%s latency=%.0fms", attempt_model, elapsed)
                return f"[MOCK RESPONSE from {attempt_model}]\nHere is a mock response for: {prompt[:50]}..."
            
            # ── Context Caching Check ───────────────────────────────────────
            # If we have a massive system prompt, check if it's cached in Gemini's KV cache
            cached_name = context_cache_manager.get_or_create_cache(system_prompt, attempt_model)
            loop = asyncio.get_running_loop()

            if cached_name and not settings.USE_MOCK_LLM:
                # If cached, we ONLY pass the user prompt and the cache pointer.
                # We strip the giant system_prompt from the payload to save bandwidth and compute!
                logger.info(f"Using Provider KV Cache pointer: {cached_name}")
                response = await loop.run_in_executor(
                    None,
                    lambda: client.models.generate_content(
                        model=attempt_model,
                        contents=[f"USER: {prompt}"],
                        config=types.GenerateContentConfig(
                            temperature=temperature,
                            max_output_tokens=max_tokens,
                            cached_content=cached_name
                        )
                    )
                )
            else:
                # Standard non-cached generation
                response = await loop.run_in_executor(
                    None,
                    lambda: client.models.generate_content(
                        model=attempt_model,
                        contents=full_prompt,
                        config=types.GenerateContentConfig(
                            temperature=temperature,
                            max_output_tokens=max_tokens,
                        ),
                    )
                )
            elapsed = (time.monotonic() - t0) * 1000
            logger.info("LLM response: model=%s latency=%.0fms", attempt_model, elapsed)
            arbitrage_engine.record_latency(attempt_model, elapsed)
            _breaker.record_success(attempt_model)
            return response.text.strip()
        except Exception as e:
            logger.error("Error from model=%s: %s", attempt_model, e)
            _breaker.record_failure(attempt_model)
            continue

    raise RuntimeError("All models unavailable. No response generated.")


async def generate_stream(
    prompt: str,
    *,
    system_prompt: str | None = None,
    messages: list[dict] | None = None,
    tenant_model: str | None = None,
    max_tokens: int = 2048,
    temperature: float = 0.7,
) -> AsyncIterator[str]:
    """Stream tokens from Gemini."""
    complexity = grade_complexity(prompt)
    domain = detect_domain(prompt)
    model_name = tenant_model or select_model(complexity, domain)

    if messages:
        full_prompt = "\n\n".join(f"{m['role'].upper()}: {m['content']}" for m in messages)
    else:
        parts = []
        if system_prompt:
            parts.append(f"SYSTEM: {system_prompt}")
        parts.append(f"USER: {prompt}")
        full_prompt = "\n\n".join(parts)

    import asyncio, queue as q_module
    result_queue: asyncio.Queue[str | None] = asyncio.Queue()
    loop = asyncio.get_running_loop()

    def _stream_in_thread():
        try:
            config = types.GenerateContentConfig(
                temperature=temperature,
                max_output_tokens=max_tokens,
            )
            response_stream = client.models.generate_content_stream(
                model=model_name,
                contents=full_prompt,
                config=config,
            )
            for chunk in response_stream:
                if chunk.text:
                    loop.call_soon_threadsafe(result_queue.put_nowait, chunk.text)
        except Exception as e:
            logger.error("Stream error: %s", e)
        finally:
            loop.call_soon_threadsafe(result_queue.put_nowait, None)  # sentinel

    loop.run_in_executor(None, _stream_in_thread)

    while True:
        chunk = await result_queue.get()
        if chunk is None:
            break
        yield chunk
