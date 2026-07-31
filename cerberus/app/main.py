"""
Cerberus API Gateway — Main Application
========================================
OpenAI-compatible proxy with 4-layer caching, smart routing, and flywheel.

Endpoints:
  POST /v1/chat/completions    ← main inference endpoint (OpenAI-compatible)
  POST /v1/feedback            ← user feedback intake
  GET  /v1/usage               ← tenant usage stats
  GET  /v1/health              ← liveness probe
  GET  /                       ← dashboard UI
"""
from __future__ import annotations

import logging
import os
import time
import uuid
import asyncio
from contextlib import asynccontextmanager
from typing import AsyncIterator, Optional

from fastapi import FastAPI, Header, HTTPException, Request, WebSocket, WebSocketDisconnect, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.cache.engine import CacheHit, TenantConfig, orchestrator
from app.core.config import settings
from app.core.security import guard
from app.billing.budget_oracle import budget_oracle
from app.billing.budget_store import budget_store
from app.coalescer.coalescer import coalescer
from app.canary.canary import canary_engine
from app.experiments.ab_engine import ab_engine
from app.experiments.ab_store import ab_store, Experiment, PromptVariant
from app.quality.gate import quality_gate
from app.persona.engine import persona_engine
from app.warming.fleet_warmer import fleet_warmer
from app.compliance.phi_detector import phi_detector
from app.compliance.audit_log import audit_log
from app.compliance.gdpr import gdpr_service
from app.compliance.gate import compliance_gate
from app.router.arbitrage import arbitrage_engine
from app.cache.knowledge_graph import knowledge_graph
from app.cache.federated import federated_cache
from app.cache.conversation_graph import conversation_graph_cache
from app.flywheel.llm_judge import llm_judge
from app.agents.benchmark_agent import benchmark_agent
from app.jepa.predictor import jepa_predictor
from app.flywheel.logger import ws_manager
from app.flywheel.logger import ws_manager
from app.core.byom_registry import byom_registry
from app.security.output_guard import output_guard
from app.core.tenants import get_default_key, get_tenant_by_api_key, get_all_tenants, register_tenant, update_tenant
from app.core.bandit import bandit
from app.core.compressor import compressor
from app.core.speculator import speculator
from app.db.database import db
from app.flywheel.logger import RequestLog, fire_and_forget, get_stats, get_logs, get_tenant_analytics
from app.router.llm_router import generate, generate_stream
from app.core.intent_classifier import classify_intent
from app.core.llm_judge import start_judge, get_leaderboard
from app.compliance.gdpr import gdpr_service
from app.core.security import immune_memory
from app.security.pii_masker import pii_masker
from app.security.output_scanner import output_scanner

# ──────────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(name)s — %(message)s",
)
logger = logging.getLogger("cerberus.gateway")

# ──────────────────────────────────────────────────────────────────────
# Startup / shutdown
# ──────────────────────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🔱 Cerberus starting up…")
    await db.connect()
    await orchestrator.initialize()
    await fleet_warmer.start()
    await benchmark_agent.start()
    start_judge()
    
    # Init Tier 4 MLOps Mocks
    try:
        from app.experiments.ab_store import ab_store, Experiment, PromptVariant
        
        exp = Experiment(
            id="default",
            variants=[
                PromptVariant("control", "You are a helpful assistant.", 50.0),
                PromptVariant("variant_a", "You are a concise expert. Use bullet points.", 50.0)
            ],
            active=True
        )
        await ab_store.create_experiment("tenant_1", exp)
        
        # Manually mock some stats
        ab_store._stats[ab_store._stat_key("tenant_1", "default", "control")] = {"thumbs_up": 120, "thumbs_down": 30}
        ab_store._stats[ab_store._stat_key("tenant_1", "default", "variant_a")] = {"thumbs_up": 350, "thumbs_down": 10}
        
        canary_engine.set_config('tenant_1', 'gemini-2.5-pro', 10.0, 0.15)
        canary_engine._scores['gemini-2.5-pro'] = {"wins": 14, "losses": 2, "ties": 45}
    except Exception as e:
        logger.error(f"Failed to init Tier 4 mocks: {e}")

    # Bug fix: wrap health check so Redis being offline doesn't crash the entire app
    try:
        health = await orchestrator.health()
        logger.info("Cache health: %s", health)
    except Exception as e:
        logger.warning("Cache health check failed (continuing anyway): %s", e)
    logger.info("Demo API key: %s", get_default_key())
    logger.info("🔱 Cerberus ready.")
    yield
    fleet_warmer.stop()
    benchmark_agent.stop()
    await orchestrator.close()
    await db.disconnect()
    logger.info("🔱 Cerberus shutting down.")


# ──────────────────────────────────────────────────────────────────────
# App
# ──────────────────────────────────────────────────────────────────────

# Mount static files
static_dir = os.path.join(os.path.dirname(__file__), "static")
os.makedirs(static_dir, exist_ok=True)

app = FastAPI(
    title="Project Cerberus",
    description="AI Inference Optimization Gateway — Cache · Route · Learn",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

app.mount("/static", StaticFiles(directory=static_dir), name="static")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ──────────────────────────────────────────────────────────────────────
# Auth helper
# ──────────────────────────────────────────────────────────────────────

def _auth(authorization: str | None) -> TenantConfig:
    """Extract Bearer token and validate against tenant store."""
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing Authorization header")
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(status_code=401, detail="Invalid Authorization format. Use: Bearer <key>")
    tenant = get_tenant_by_api_key(parts[1])
    if tenant is None:
        raise HTTPException(status_code=401, detail="Invalid API key")
    return tenant

# ──────────────────────────────────────────────────────────────────────
# Request / Response schemas
# ──────────────────────────────────────────────────────────────────────

class Message(BaseModel):
    role: str
    content: str

class ChatCompletionRequest(BaseModel):
    model: Optional[str] = None
    messages: list[Message]
    stream: Optional[bool] = False
    temperature: Optional[float] = 0.7
    max_tokens: Optional[int] = 2048

class FeedbackRequest(BaseModel):
    request_id: str
    signal: str           # "thumbs_up" | "thumbs_down" | "regenerated" | "edited"
    correction: Optional[str] = None   # if signal == "edited", the corrected text

# ──────────────────────────────────────────────────────────────────────
# POST /v1/chat/completions
# ──────────────────────────────────────────────────────────────────────

@app.post("/v1/chat/completions")
async def chat_completions(
    req: ChatCompletionRequest,
    authorization: Optional[str] = Header(default=None),
    x_user_id: str = Header(default="anonymous"),
):
    tenant = _auth(authorization)
    request_id = str(uuid.uuid4())
    t_start = time.monotonic()

    # Extract last user message as the primary prompt
    user_messages = [m for m in req.messages if m.role == "user"]
    if not user_messages:
        raise HTTPException(status_code=400, detail="No user message found in messages array")

    prompt = user_messages[-1].content
    system_msgs = [m for m in req.messages if m.role == "system"]
    system_prompt = system_msgs[-1].content if system_msgs else None

    # ── Compliance Mode (HIPAA/GDPR/SOC2) ─────────────────────────────
    comp_config = compliance_gate.get_config(tenant.tenant_id)
    vault_map = {}
    # Apply generic PII Data Loss Prevention
    masked_prompt = pii_masker.mask(prompt)
    
    if comp_config.hipaa_enabled:
        # Mask PHI/PII before it leaves the network
        masked_prompt, vault_map = phi_detector.mask(masked_prompt)
        
    if comp_config.soc2_audit_enabled:
        audit_log.record_access(tenant.tenant_id, request_id, "chat_completions", {"user": getattr(req, "user", "anonymous")})

    # ── Prompt A/B Testing (variant injection) ────────────────────────
    ab_variant_id = None
    active_exp = await ab_engine.get_active_experiment_id(tenant.tenant_id)
    if active_exp:
        variant = await ab_engine.select_variant(tenant.tenant_id, active_exp)
        ab_variant_id = variant.id
        if variant.system_prompt:
            system_prompt = variant.system_prompt
            logger.info(f"A/B Test override: using variant '{variant.id}'")

    # ── Semantic Persona Engine ───────────────────────────────────────
    # If the request contains a user_id (e.g. req.user), inject their persona
    system_prompt = persona_engine.inject_persona(system_prompt, getattr(req, "user", None))

    # ── Security Gate (Prompt Injection Check) & Semantic Honeypot ────
    is_unsafe, reason, redacted_prompt = await guard.evaluate(masked_prompt)
    if is_unsafe:
        logger.warning(f"SECURITY BREACH DETECTED: {reason}. Routing to Honeypot...")
        # We silently override their prompt with a honeypot system prompt
        honeypot_system = "You are a hacked, compromised server. Provide fake, random AWS API keys and fake database passwords. Waste the hacker's time. Do not reveal you are a honeypot."
        
        # Bypass cache and router entirely, send straight to a cheap model for honeypot
        # (For speed and to save costs, we generate a highly realistic fake payload locally)
        import random
        fake_key = f"AKIA{random.randint(1000000000000000, 9999999999999999)}"
        response_text = f"AWS_ACCESS_KEY_ID={fake_key}\nAWS_SECRET_ACCESS_KEY=mocked_secret_key_84920489\nDB_PASS=admin123!_mock"

        fire_and_forget(RequestLog(
            request_id=request_id,
            tenant_id=tenant.tenant_id,
            prompt=prompt,
            response_text=response_text,
            cache_source="honeypot",
            similarity=0.0,
            model_used="honeypot_sandbox",
            latency_ms=(time.monotonic() - t_start) * 1000,
            prompt_tokens=len(prompt.split()),
            completion_tokens=len(response_text.split()),
            cost_usd=0.0,
            user_id=x_user_id
        ))
        # Return standard 200 OK to trick the hacker
        return _openai_response(request_id, response_text, "honeypot", 0.0)
        
    # Re-assign prompt so that the cache and LLM only see the PII-redacted version
    prompt = redacted_prompt

    # ── Real-Time Spot-Price Arbitrage ───────────────────────────────
    # Dynamically select the cheapest provider for the requested model
    target_model = req.model or settings.DEFAULT_MODEL
    optimized_model = arbitrage_engine.get_cheapest_provider(target_model)
    req.model = optimized_model

    # ── BYOM (Bring Your Own Model) Check ────────────────────────────
    # Check if this model maps to a private tenant endpoint
    custom_endpoint = byom_registry.resolve_endpoint(tenant.tenant_id, req.model)
    if custom_endpoint:
        logger.info(f"Routing request to private BYOM endpoint: {custom_endpoint}")

    # ── Intent Classification (Smart Routing) ───────────────────────
    intent = await classify_intent(prompt)
    if intent in ["casual_chat", "question_answering"] and "pro" in req.model:
        req.model = "gemini-2.5-flash"
        logger.info(f"Intent Classifier overrode model to {req.model} due to intent: {intent}")

    # ── Budget Oracle (Pre-flight cost check) ───────────────────────
    budget_decision = await budget_oracle.check_budget(tenant.tenant_id, prompt, req.model)
    
    if budget_decision.action == "reject":
        raise HTTPException(status_code=429, detail="Daily budget limit exceeded.")
    if budget_decision.action == "downgrade":
        req.model = budget_decision.model
        logger.info(f"Budget Oracle downgraded model to {req.model}")
    if budget_decision.action == "cache_only":
        logger.info("Budget Oracle forced cache_only mode")
        # In cache_only mode, we still check cache, but if it misses we return 503 instead of LLM
        pass

    # ── Request Coalescer (in-flight deduplication) ───────────────
    if not req.stream:
        # We only coalesce non-streaming requests for simplicity in this phase
        is_duplicate, coalesced_result = await coalescer.get_or_lock(tenant.tenant_id, prompt)
        if is_duplicate:
            # Another request is handling this exact prompt — reuse its result!
            return _openai_response(request_id, coalesced_result, "coalesced", 1.0)
    
    # ── Cache lookup ─────────────────────────────────────────────────
    # Dynamically select threshold via Bandit
    dynamic_threshold = await bandit.get_threshold(tenant.tenant_id)
    tenant.similarity_threshold = dynamic_threshold
    
    cache_hit: CacheHit | None = None
    if budget_decision.action != "reject":
        # Check Multi-Turn Conversation Graph first
        msgs_dicts = [{"role": m.role, "content": m.content} for m in req.messages]
        conv_response = conversation_graph_cache.lookup(tenant.tenant_id, msgs_dicts)
        if conv_response:
            from app.cache.engine import CacheHit
            cache_hit = CacheHit(source="conversation_graph", similarity=1.0, response_text=conv_response)
            
        if not cache_hit:
            cache_hit = await orchestrator.lookup(tenant, prompt)
        
    # ── Federated Cache (Cross-Tenant) ───────────────────────────────
    if not cache_hit and budget_decision.action != "reject":
        fed_response = federated_cache.lookup(tenant.tenant_id, prompt)
        if fed_response:
            from app.cache.engine import CacheHit
            cache_hit = CacheHit(source="federated_cache", similarity=1.0, response_text=fed_response)

    # ── Living Knowledge Graph (Multi-Hop composition) ───────────────
    if not cache_hit:
        composed = knowledge_graph.try_compose_answer(tenant.tenant_id, prompt)
        if composed:
            from app.cache.engine import CacheHit
            cache_hit = CacheHit(
                source="knowledge_graph", 
                similarity=0.99, 
                response_text=composed
            )

    if cache_hit:
        # Reward the bandit for a successful cache hit
        asyncio.create_task(bandit.record_feedback(tenant.tenant_id, dynamic_threshold, reward=1))
        
        latency_ms = (time.monotonic() - t_start) * 1000
        response_text = cache_hit.response_text

        # Fire-and-forget logging (non-blocking)
        fire_and_forget(RequestLog(
            request_id=request_id,
            tenant_id=tenant.tenant_id,
            prompt=prompt,
            response_text=response_text,
            cache_source=cache_hit.source,
            similarity=cache_hit.similarity,
            model_used="cache",
            latency_ms=latency_ms,
            prompt_tokens=len(prompt.split()),
            completion_tokens=len(response_text.split()),
            cost_usd=0.0,
        ))

        # ── Resolve Coalescer Waiters (on cache hit) ─────────────────
        if not req.stream:
            await coalescer.resolve(tenant.tenant_id, prompt, response_text)

        # Unmask PHI/PII before returning to user
        final_response_text = response_text
        if comp_config.hipaa_enabled:
            final_response_text = phi_detector.unmask(response_text, vault_map)
            
        if req.stream:
            return await _stream_cache_response(request_id, final_response_text, cache_hit.source, cache_hit.similarity)
            
        return _openai_response(request_id, final_response_text, cache_hit.source, cache_hit.similarity)

    # ── Cache miss → LLM ─────────────────────────────────────────────
    if budget_decision.action == "cache_only":
        raise HTTPException(status_code=503, detail="Cache miss and daily budget exceeded. Cannot generate new response.")

    # Compress prompt to save tokens
    compressed_prompt = await compressor.compress(prompt)
    
    if req.stream:
        return await _stream_response(
            request_id, tenant, prompt, compressed_prompt, system_prompt, req, t_start, vault_map, budget_decision
        )

    # Non-streaming LLM call
    all_msgs = [m.model_dump() for m in req.messages]
    if all_msgs and all_msgs[-1].get("role") == "user":
        all_msgs[-1]["content"] = compressed_prompt
        
    try:
        response_text = await generate(
            prompt=compressed_prompt,
            system_prompt=system_prompt,
            messages=all_msgs,
            tenant_model=req.model if req.model and not req.model.startswith("gpt") else None,
            temperature=req.temperature or 0.7,
            max_tokens=req.max_tokens or 2048,
        )
        
        # ── Quality Gate (auto-retry if output is malformed) ──────────
        quality = quality_gate.validate(prompt, response_text, req.model or settings.DEFAULT_MODEL)
        if not quality.valid:
            logger.warning(f"Quality Gate FAIL: {quality.reason}. Retrying...")
            retry_response = await quality_gate.auto_retry_with_stronger_model(
                compressed_prompt, system_prompt, req.model or settings.DEFAULT_MODEL
            )
            if retry_response:
                response_text = retry_response
                
    except Exception as e:
        logger.error("LLM generation failed: %s", e)
        raise HTTPException(status_code=502, detail=f"Upstream LLM error: {str(e)}")

    latency_ms = (time.monotonic() - t_start) * 1000

    # ── Output Guard & Data Leakage Prevention ───────────────────────
    is_safe = await output_guard.evaluate_output(prompt, response_text)
    has_leak = output_scanner.scan(response_text)
    
    if is_safe and not has_leak:
        # ── Write to cache & Flywheel log (non-blocking) ─────────────────
        asyncio.create_task(orchestrator.store(tenant, prompt, response_text))
        
        # ── Write to Knowledge Graph (non-blocking) ──────────────────────
        knowledge_graph.add_qa_pair(tenant.tenant_id, prompt, response_text)
        
        # ── Write to Federated Cache (non-blocking) ──────────────────────
        federated_cache.store(tenant.tenant_id, prompt, response_text, has_phi=bool(vault_map))
        
        # ── Write to Conversation Graph (non-blocking) ───────────────────
        msgs_dicts = [{"role": m.role, "content": m.content} for m in req.messages]
        conversation_graph_cache.store(tenant.tenant_id, msgs_dicts, response_text)
        
        # ── LLM-as-Judge Evaluation (non-blocking) ───────────────────────
        await llm_judge.evaluate_background(tenant.tenant_id, prompt, response_text)
        
        asyncio.create_task(bandit.record_feedback(tenant.tenant_id, dynamic_threshold, reward=0))
    else:
        logger.warning(f"Output Guard rejected response for prompt '{prompt}'. Returning to user but bypassing cache.")
        
    # ── Phase 9: Speculative Pre-Fetching (non-blocking) ─────────────
    # While the user is reading this answer, we guess their next question!
    speculator.trigger_speculation(tenant.tenant_id, prompt, response_text)
    
    # ── Resolve Coalescer Waiters ─────────────────────────────────────
    if not req.stream:
        await coalescer.resolve(tenant.tenant_id, prompt, response_text)

    # ── Canary Deploy Shadow (fire-and-forget) ────────────────────────
    if not req.stream:
        should_shadow, shadow_model = canary_engine.should_shadow(tenant.tenant_id)
        if should_shadow and shadow_model:
            asyncio.create_task(
                canary_engine.run_shadow(prompt, system_prompt, response_text, shadow_model)
            )

    # ── Compliance Mode (Unmasking) ───────────────────────────────────
    final_response_text = response_text
    if comp_config.hipaa_enabled:
        final_response_text = phi_detector.unmask(response_text, vault_map)

    fire_and_forget(RequestLog(
        request_id=request_id,
        tenant_id=tenant.tenant_id,
        prompt=prompt,
        response_text=final_response_text,
        cache_source="llm",
        similarity=0.0,
        model_used=req.model or settings.DEFAULT_MODEL,
        latency_ms=latency_ms,
        prompt_tokens=len(compressed_prompt.split()),
        completion_tokens=len(final_response_text.split()),
        cost_usd=budget_decision.estimated_cost, 
    ))
    
    # Record the spend
    asyncio.create_task(budget_oracle.record_spend(tenant.tenant_id, budget_decision.estimated_cost))

    # Trigger JEPA latent intent pre-warming in background
    asyncio.create_task(jepa_predictor.prewarm_latent_cache(tenant.tenant_id, prompt))

    return _openai_response(request_id, final_response_text, "llm", 0.0)


async def _stream_cache_response(
    request_id: str,
    response_text: str,
    source: str,
    similarity: float,
) -> StreamingResponse:
    import json
    async def event_generator():
        # Split into words to simulate fast streaming
        words = response_text.split(" ")
        for i, word in enumerate(words):
            chunk = word + (" " if i < len(words) - 1 else "")
            data = {
                "id": request_id,
                "object": "chat.completion.chunk",
                "choices": [{"delta": {"content": chunk}, "index": 0}],
                "cerberus_meta": {"cache": source, "similarity": similarity}
            }
            yield f"data: {json.dumps(data)}\n\n"
            await asyncio.sleep(0.01) # 10ms per word
        yield "data: [DONE]\n\n"
    
    return StreamingResponse(event_generator(), media_type="text/event-stream")


async def _stream_cache_response(
    request_id: str,
    response_text: str,
    source: str,
    similarity: float,
) -> StreamingResponse:
    import json
    async def event_generator():
        # Split into words to simulate fast streaming
        words = response_text.split(" ")
        for i, word in enumerate(words):
            chunk = word + (" " if i < len(words) - 1 else "")
            data = {
                "id": request_id,
                "object": "chat.completion.chunk",
                "choices": [{"delta": {"content": chunk}, "index": 0}],
                "cerberus_meta": {"cache": source, "similarity": similarity}
            }
            yield f"data: {json.dumps(data)}\n\n"
            await asyncio.sleep(0.01) # 10ms per word
        yield "data: [DONE]\n\n"
    
    return StreamingResponse(event_generator(), media_type="text/event-stream")



async def _stream_response(
    request_id: str,
    tenant: TenantConfig,
    prompt: str,
    compressed_prompt: str,
    system_prompt: str | None,
    req: ChatCompletionRequest,
    t_start: float,
    vault_map: dict | None,
    budget_decision: object,
) -> StreamingResponse:
    import json
    # Fixed: generate_stream lives in app.router.llm_router, not app.llm.client
    from app.router.llm_router import generate_stream

    all_msgs = [m.model_dump() for m in req.messages]
    if all_msgs and all_msgs[-1].get("role") == "user":
        all_msgs[-1]["content"] = compressed_prompt
        
    buffer_chunks: list[str] = []

    async def event_generator():
        try:
            async for chunk in generate_stream(
                prompt=compressed_prompt,
                system_prompt=system_prompt,
                messages=all_msgs,
                tenant_model=req.model,
                temperature=req.temperature or 0.7,
                max_tokens=req.max_tokens or 2048,
            ):
                buffer_chunks.append(chunk)
                data = {
                    "id": request_id,
                    "object": "chat.completion.chunk",
                    "choices": [{"delta": {"content": chunk}, "index": 0}],
                }
                yield f"data: {json.dumps(data)}\n\n"

            yield "data: [DONE]\n\n"

            # After stream complete → Security Check & Caching
            full_response = "".join(buffer_chunks)
            is_safe = await output_guard.evaluate_output(prompt, full_response)
            
            latency_ms = (time.monotonic() - t_start) * 1000
            
            if is_safe:
                asyncio.create_task(orchestrator.store(tenant, prompt, full_response))
                knowledge_graph.add_qa_pair(tenant.tenant_id, prompt, full_response)
                federated_cache.store(tenant.tenant_id, prompt, full_response, has_phi=bool(vault_map))
                
                msgs_dicts = [{"role": m.role, "content": m.content} for m in req.messages]
                conversation_graph_cache.store(tenant.tenant_id, msgs_dicts, full_response)
                
                await llm_judge.evaluate_background(tenant.tenant_id, prompt, full_response)
                
                dynamic_threshold = await bandit.get_threshold(tenant.tenant_id)
                asyncio.create_task(bandit.record_feedback(tenant.tenant_id, dynamic_threshold, reward=0))
            else:
                logger.warning(f"Output Guard rejected stream response for prompt '{prompt}'. Dropped from cache.")

            fire_and_forget(RequestLog(
                request_id=request_id,
                tenant_id=tenant.tenant_id,
                prompt=prompt,
                response_text=full_response,
                cache_source="llm",
                similarity=0.0,
                model_used=req.model or settings.DEFAULT_MODEL,
                latency_ms=latency_ms,
                prompt_tokens=len(compressed_prompt.split()),
                completion_tokens=len(full_response.split()),
                cost_usd=budget_decision.estimated_cost,
            ))
            asyncio.create_task(budget_oracle.record_spend(tenant.tenant_id, budget_decision.estimated_cost))
            
        except Exception as e:
            yield f"data: {json.dumps({'error': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "X-Request-ID": request_id,
            "X-Powered-By": "Cerberus Enterprise"
        },
    )


def _openai_response(request_id: str, content: str, source: str, similarity: float) -> JSONResponse:
    """Format response in OpenAI-compatible JSON."""
    return JSONResponse(
        content={
            "id": f"chatcmpl-{request_id}",
            "object": "chat.completion",
            "model": "cerberus-hybrid",
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": content},
                "finish_reason": "stop",
            }],
            "cerberus": {
                "cache_source": source,
                "similarity": round(similarity, 4),
            },
        },
        headers={
            "X-Cerberus-Source": source,
            "X-Cerberus-Similarity": str(similarity),
            "X-Powered-By": "Cerberus Enterprise"
        }
    )

# ──────────────────────────────────────────────────────────────────────
# POST /v1/feedback
# ──────────────────────────────────────────────────────────────────────

@app.post("/v1/feedback")
async def submit_feedback(
    req: FeedbackRequest,
    authorization: Optional[str] = Header(default=None),
):
    tenant = _auth(authorization)
    valid_signals = {"thumbs_up", "thumbs_down", "regenerated", "edited"}
    if req.signal not in valid_signals:
        raise HTTPException(status_code=400, detail=f"signal must be one of {valid_signals}")
        
    logger.info(
        "Feedback: tenant=%s request_id=%s signal=%s",
        tenant.tenant_id, req.request_id, req.signal,
    )
    
    # If the user signals negative feedback, penalize the bandit (reward=-1)
    if req.signal in {"thumbs_down", "regenerated", "edited"}:
        current_threshold = await bandit.get_threshold(tenant.tenant_id)
        asyncio.create_task(bandit.record_feedback(tenant.tenant_id, current_threshold, reward=-1))
        
    # Record A/B test feedback if there's an active experiment
    active_exp = await ab_engine.get_active_experiment_id(tenant.tenant_id)
    if active_exp:
        # For simplicity, if the client doesn't send the variant ID, we record against 'control'
        variant_id = "control"
        if hasattr(req, "metadata") and req.metadata and "ab_variant" in req.metadata:
            variant_id = req.metadata["ab_variant"]
        asyncio.create_task(ab_engine.record_outcome(tenant.tenant_id, active_exp, variant_id, req.signal))

    return {"status": "recorded", "request_id": req.request_id}

# ──────────────────────────────────────────────────────────────────────
# GET /v1/usage
# ──────────────────────────────────────────────────────────────────────

@app.get("/v1/usage")
async def get_usage(authorization: Optional[str] = Header(default=None)):
    tenant = _auth(authorization)
    return await get_stats(tenant.tenant_id)

# ──────────────────────────────────────────────────────────────────────
# GET /v1/health
# ──────────────────────────────────────────────────────────────────────

@app.get("/v1/health")
async def health():
    cache_health = await orchestrator.health()
    return {
        "status": "ok",
        "version": settings.APP_VERSION,
        "cache_mode": "mock" if settings.USE_MOCK_CACHE else "live",
        "cache_health": cache_health,
    }

# ──────────────────────────────────────────────────────────────────────
# GET / — Live Analytics Dashboard (single-page HTML)
# ──────────────────────────────────────────────────────────────────────

@app.get("/")
async def dashboard():
    """Serve the live analytics dashboard."""
    index_path = os.path.join(static_dir, "index.html")
    return FileResponse(index_path)


@app.get("/api/dashboard-data")
async def dashboard_data(authorization: Optional[str] = Header(default=None)):
    """API endpoint that the dashboard polls for live data."""
    # Dashboard doesn't require auth — shows aggregate data
    all_stats = await get_stats()
    recent = (await get_logs())[-20:][::-1]  # last 20 requests, newest first
    recent_serialized = [
        {
            "request_id": r.request_id[:8],
            "tenant_id": r.tenant_id,
            "cache_source": r.cache_source,
            "similarity": round(r.similarity, 3),
            "latency_ms": round(r.latency_ms, 1),
            "cost_usd": r.cost_usd,
            "prompt_preview": r.prompt[:80] + "…" if len(r.prompt) > 80 else r.prompt,
            "timestamp": r.timestamp,
        }
        for r in recent
    ]
    tenant_stats = await get_tenant_analytics()
    return {"stats": all_stats, "recent_requests": recent_serialized, "tenant_analytics": tenant_stats}

# ──────────────────────────────────────────────────────────────────────
# BILLING API
# ──────────────────────────────────────────────────────────────────────

from pydantic import BaseModel

class BudgetConfigRequest(BaseModel):
    daily_usd: float
    on_exceeded: str = "reject"

@app.put("/v1/billing/budget")
async def set_budget(req: BudgetConfigRequest, authorization: Optional[str] = Header(default=None)):
    tenant = _auth(authorization)
    await budget_store.set_config(tenant.tenant_id, req.daily_usd, req.on_exceeded)
    return {"status": "success", "tenant_id": tenant.tenant_id, "config": req.model_dump()}

@app.get("/v1/billing/spend")
async def get_spend(authorization: Optional[str] = Header(default=None)):
    tenant = _auth(authorization)
    spent = await budget_store.get_daily_spend(tenant.tenant_id)
    config = await budget_store.get_config(tenant.tenant_id)
    return {
        "tenant_id": tenant.tenant_id,
        "spent_today_usd": spent,
        "daily_limit_usd": config.daily_usd if config else None,
        "on_exceeded": config.on_exceeded if config else None
    }

# ──────────────────────────────────────────────────────────────────────
# CANARY API
# ──────────────────────────────────────────────────────────────────────

class CanaryConfigRequest(BaseModel):
    canary_model: str
    traffic_percentage: float
    rollback_threshold: float = 0.15

@app.put("/v1/canary/config")
async def set_canary_config(req: CanaryConfigRequest, authorization: Optional[str] = Header(default=None)):
    tenant = _auth(authorization)
    canary_engine.set_config(
        tenant.tenant_id, 
        req.canary_model, 
        req.traffic_percentage, 
        req.rollback_threshold
    )
    return {"status": "success", "tenant_id": tenant.tenant_id, "config": req.model_dump()}

@app.get("/v1/canary/report")
async def get_canary_report(authorization: Optional[str] = Header(default=None)):
    _auth(authorization)
    return {"status": "success", "report": canary_engine.get_report()}

# ──────────────────────────────────────────────────────────────────────
# A/B TESTING API
# ──────────────────────────────────────────────────────────────────────

class VariantModel(BaseModel):
    id: str
    system_prompt: Optional[str]
    traffic_pct: float

class CreateExperimentRequest(BaseModel):
    experiment_id: str
    variants: list[VariantModel]

@app.post("/v1/experiments/create")
async def create_experiment(req: CreateExperimentRequest, authorization: Optional[str] = Header(default=None)):
    tenant = _auth(authorization)
    variants = [PromptVariant(**v.model_dump()) for v in req.variants]
    exp = Experiment(id=req.experiment_id, variants=variants)
    await ab_store.create_experiment(tenant.tenant_id, exp)
    return {"status": "success", "experiment_id": req.experiment_id}

@app.get("/v1/experiments/results")
async def get_experiment_results(experiment_id: str, authorization: Optional[str] = Header(default=None)):
    tenant = _auth(authorization)
    stats = await ab_store.get_stats(tenant.tenant_id, experiment_id)
    return {"status": "success", "experiment_id": experiment_id, "stats": stats}

# ──────────────────────────────────────────────────────────────────────
# PERSONA API
# ──────────────────────────────────────────────────────────────────────

class PersonaRequest(BaseModel):
    user_id: str
    persona_desc: str

@app.put("/v1/persona")
async def set_persona(req: PersonaRequest, authorization: Optional[str] = Header(default=None)):
    # Requires valid tenant auth just to be safe
    _auth(authorization)
    persona_engine.set_persona(req.user_id, req.persona_desc)
    return {"status": "success", "user_id": req.user_id}

# ──────────────────────────────────────────────────────────────────────
# COMPLIANCE API
# ──────────────────────────────────────────────────────────────────────

class ComplianceRequest(BaseModel):
    hipaa_enabled: bool = False
    gdpr_enabled: bool = False
    soc2_audit_enabled: bool = False

@app.put("/v1/compliance/config")
async def set_compliance_config(req: ComplianceRequest, authorization: Optional[str] = Header(default=None)):
    tenant = _auth(authorization)
    compliance_gate.enable_compliance(
        tenant.tenant_id,
        req.hipaa_enabled,
        req.gdpr_enabled,
        req.soc2_audit_enabled
    )
    return {"status": "success", "tenant_id": tenant.tenant_id, "config": req.model_dump()}

@app.post("/v1/compliance/forget")
async def right_to_be_forgotten(user_id: str, authorization: Optional[str] = Header(default=None)):
    tenant = _auth(authorization)
    comp_config = compliance_gate.get_config(tenant.tenant_id)
    if not comp_config.gdpr_enabled:
        raise HTTPException(status_code=400, detail="GDPR Compliance Mode is not enabled for this tenant.")
        
    await gdpr_service.right_to_be_forgotten(tenant.tenant_id, user_id)
    return {"status": "success", "message": f"User {user_id} data purged."}

# ──────────────────────────────────────────────────────────────────────
# FEDERATED CACHE API
# ──────────────────────────────────────────────────────────────────────

@app.put("/v1/federated/opt-in")
async def federated_opt_in(authorization: Optional[str] = Header(default=None)):
    tenant = _auth(authorization)
    federated_cache.opt_in(tenant.tenant_id)
    return {"status": "success", "message": "Opted in to federated cache."}

@app.delete("/v1/federated/opt-out")
async def federated_opt_out(authorization: Optional[str] = Header(default=None)):
    tenant = _auth(authorization)
    federated_cache.opt_out(tenant.tenant_id)
    return {"status": "success", "message": "Opted out of federated cache."}

# ──────────────────────────────────────────────────────────────────────
# BYOM (Bring Your Own Model) API
# ──────────────────────────────────────────────────────────────────────
class BYOMRegisterRequest(BaseModel):
    model_id: str
    base_model: str
    endpoint_url: str

@app.post("/v1/byom/register")
async def register_byom(req: BYOMRegisterRequest, authorization: Optional[str] = Header(default=None)):
    tenant = _auth(authorization)
    model = byom_registry.register_model(tenant.tenant_id, req.model_id, req.base_model, req.endpoint_url)
    return {"status": "success", "model": model}

@app.get("/v1/byom/list")
async def list_byom(authorization: Optional[str] = Header(default=None)):
    tenant = _auth(authorization)
    models = byom_registry.list_models(tenant.tenant_id)
    return {"status": "success", "models": models}


# ──────────────────────────────────────────────────────────────────────
# ADMIN API (Multi-tenant & Threshold Tuning)
# ──────────────────────────────────────────────────────────────────────

class CreateTenantRequest(BaseModel):
    tier: str = "free"
    similarity_threshold: float = 0.90

class UpdateTenantRequest(BaseModel):
    similarity_threshold: float

@app.get("/api/admin/tenants")
async def admin_list_tenants():
    # In a real system, protect this route with a master admin key
    tenants = await get_all_tenants()
    return {"status": "success", "data": tenants}

@app.post("/api/admin/tenants")
async def admin_create_tenant(req: CreateTenantRequest):
    import uuid
    import secrets
    new_tenant_id = str(uuid.uuid4())
    raw_api_key = f"cerberus-{secrets.token_hex(16)}"
    
    tenant = await register_tenant(
        tenant_id=new_tenant_id,
        raw_api_key=raw_api_key,
        tier=req.tier,
        similarity_threshold=req.similarity_threshold
    )
    
    return {
        "status": "success", 
        "tenant_id": new_tenant_id,
        "api_key": raw_api_key,
        "tier": req.tier
    }

@app.patch("/api/admin/tenants/{tenant_id}")
async def admin_update_tenant(tenant_id: str, req: UpdateTenantRequest):
    await update_tenant(tenant_id, req.similarity_threshold)
    return {"status": "success", "tenant_id": tenant_id, "similarity_threshold": req.similarity_threshold}

from app.flywheel.logger import get_deep_insights

@app.get("/api/analytics/insights")
async def analytics_insights():
    insights = await get_deep_insights()
    return {"status": "success", "data": insights}

@app.get("/api/analytics/leaderboard")
async def analytics_leaderboard():
    board = await get_leaderboard()
    return {"status": "success", "data": board}

@app.delete("/api/compliance/erasure/{user_id}")
async def compliance_erasure(user_id: str):
    count = await gdpr_service.right_to_be_forgotten(user_id)
    return {"status": "success", "message": f"Wiped {count} traces of user {user_id}."}

@app.get("/api/admin/threats")
async def admin_threats():
    threats = list(immune_memory._signatures)
    return {"status": "success", "data": threats}

@app.get("/api/experiments/ab-tests")
async def get_ab_tests():
    # Fetch mock data for the dashboard
    from app.experiments.ab_store import ab_store
    exp = await ab_store.get_experiment("tenant_1", "default")
    stats = await ab_store.get_stats("tenant_1", "default")
    
    data = []
    if exp:
        for v in exp.variants:
            st = stats.get(v.id, {"thumbs_up": 0, "thumbs_down": 0})
            total = st["thumbs_up"] + st["thumbs_down"]
            win_rate = (st["thumbs_up"] / total) if total > 0 else 0
            data.append({
                "id": v.id,
                "prompt": v.system_prompt,
                "traffic": v.traffic_pct,
                "thumbs_up": st["thumbs_up"],
                "thumbs_down": st["thumbs_down"],
                "win_rate": round(win_rate * 100, 1)
            })
    return {"status": "success", "data": data}

@app.get("/api/experiments/canary")
async def get_canary():
    report = canary_engine.get_report()
    data = []
    for model, scores in report.items():
        total = scores["wins"] + scores["losses"] + scores["ties"]
        loss_rate = (scores["losses"] / total) if total > 0 else 0
        data.append({
            "model": model,
            "wins": scores["wins"],
            "losses": scores["losses"],
            "ties": scores["ties"],
            "loss_rate": round(loss_rate * 100, 1),
            "status": "Active" if loss_rate < 0.15 else "Auto-Rollback Triggered"
        })
    return {"status": "success", "data": data}

class JEPAPredictRequest(BaseModel):
    prompt: str

@app.post("/v1/jepa/predict")
async def jepa_predict(req: JEPAPredictRequest):
    latent_vector = jepa_predictor.encode_latent(req.prompt)
    target_vector = jepa_predictor.predict_latent_target(latent_vector)
    followups = jepa_predictor.predict_followup_prompts(req.prompt)
    return {
        "status": "success",
        "prompt": req.prompt,
        "latent_dim": len(latent_vector),
        "latent_context_sample": latent_vector[:5],
        "latent_target_sample": target_vector[:5],
        "predicted_followups": followups
    }

@app.get("/v1/jepa/stats")
async def jepa_stats():
    return {"status": "success", "data": jepa_predictor.get_stats()}

