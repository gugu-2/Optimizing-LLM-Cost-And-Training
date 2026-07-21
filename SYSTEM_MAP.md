# 🗺️ PROJECT CERBERUS — Complete System Map
### Every Component · Every Sub-Detail · Every Data Flow
*The definitive technical map — if it's in the system, it's on this map*

---

## 📐 READING GUIDE

This map is organized in layers, exactly like the system itself:

| Section | What It Covers |
|---|---|
| [1. Request Journey](#1-complete-request-journey) | What happens to a single request — step by step |
| [2. Layer Deep-Dives](#2-layer-deep-dives) | Every component inside each layer with full sub-details |
| [3. Data Flows](#3-data-flows) | How data moves between components |
| [4. Database Map](#4-database-map) | Every table, column, index, and relationship |
| [5. Infrastructure Map](#5-infrastructure-map) | Kubernetes, networking, scaling |
| [6. Phase Build Map](#6-phase-build-map) | What gets built, in what order, by whom |
| [7. Business Model Map](#7-business-model-map) | Pricing, revenue, GTM |
| [8. File & Code Map](#8-file--code-map) | Every file, its purpose, its current status |

---

## 1. COMPLETE REQUEST JOURNEY

> A single user request from `POST /v1/chat/completions` to response — every decision point mapped.

```
USER APPLICATION
│
│  POST /v1/chat/completions
│  {
│    "model": "gpt-4",
│    "messages": [{"role": "user", "content": "How do I deploy on Kubernetes?"}]
│  }
│
▼
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LAYER 1: GATEWAY (Rust/Axum — target: <0.5ms overhead)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
│
├─ [1.1] TLS Termination
│         → mTLS between internal services (Linkerd sidecar)
│         → Outward-facing TLS 1.3
│
├─ [1.2] Authentication
│         → Extract Bearer token from Authorization header
│         → SHA-256 hash the token
│         → Redis lookup: GET api_key:{hash}
│              → FOUND   → load tenant_id, budget_cap, rate_limit, tier
│              → NOT FOUND → 401 Unauthorized (immediate reject)
│
├─ [1.3] Rate Limiting (Token Bucket per tenant)
│         → Redis key: rate_limit:{tenant_id}
│         → Check current token count
│              → TOKENS > 0  → decrement + continue
│              → TOKENS = 0  → 429 Too Many Requests + Retry-After header
│
├─ [1.4] Budget Guard
│         → Redis key: budget:{tenant_id}:current_month
│         → Check current_month_spend vs budget_cap
│              → UNDER BUDGET → continue
│              → OVER BUDGET  → 402 Payment Required
│
├─ [1.5] Request Enrichment
│         → Attach: request_id (UUIDv7), tenant_id, timestamp
│         → Start OpenTelemetry trace span
│         → Forward to Cache Orchestrator via gRPC
│
▼
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LAYER 2: CACHE ORCHESTRATION (Python/gRPC — target: <5ms for hits)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
│
├─ [2.1] PII Redactor (Microsoft Presidio)
│         → Scan prompt for: NAME, EMAIL, PHONE, CREDIT_CARD, SSN, IP_ADDRESS
│         → Anonymize with tokens: "John Smith" → "[PERSON_1]"
│         → Store mapping in request context for re-injection after response
│         → Log PII detection event to audit trail
│
├─ [2.2] Prompt Normalizer
│         → Lowercase the text
│         → Strip leading/trailing whitespace
│         → Collapse multiple spaces
│         → Remove common filler ("please", "kindly", "hey there")
│         → Goal: "How do I deploy K8s?" == "how to deploy kubernetes?"
│
├─ [2.3] Security Gate
│         → Check for prompt injection patterns (known attack signatures)
│         → Check for jailbreak attempts ("ignore previous instructions")
│         → Embedding drift check: is this query far from any known safe topic?
│         → Role-violation check: does request exceed tenant's configured scope?
│              → SAFE  → continue
│              → UNSAFE → 400 Bad Request + log to cache_security_events table
│
├─ [2.4] Prefix Cache Check (Radix Trie in Redis)
│         → Extract system prompt from the messages array
│         → Look up in Radix Trie: Does any cached prefix match this system prompt?
│              → HIT  → Load KV state → fast-path to vLLM (skip embedding & vector search)
│              → MISS → continue to next step
│         → Purpose: If 100 requests share the same system prompt, compute it ONCE
│
├─ [2.5] Exact Cache Check (Redis)
│         → canonical_prompt = normalized_prompt
│         → hash = SHA-256(tenant_id + ":" + canonical_prompt)
│         → Redis GET exact:{hash}
│              → HIT (latency: ~0.3ms)
│              │    → Deserialize cached response
│              │    → Re-inject PII placeholders with original values
│              │    → Return response + headers: X-Cache: HIT, X-Cache-Source: exact
│              │    → Fire ASYNC event to Flywheel (non-blocking)
│              │    → DONE — user gets response in ~1ms total
│              └── MISS → continue
│
├─ [2.6] Embedding Service Call (HuggingFace TEI server)
│         → POST http://tei-service/embed {"inputs": canonical_prompt}
│         → Returns: float32 vector [384 or 768 dimensions]
│         → Model: BAAI/bge-small-en-v1.5 (fast) or bge-m3 (accurate)
│         → Latency: ~8-15ms (dynamically batched)
│
├─ [2.7] Semantic Cache Check (Qdrant)
│         → query: vector search in collection "semantic_cache"
│         → filter: tenant_id == current_tenant_id
│         → top_k: 5 results
│         → Each result has: response, similarity_score, created_at, usage_count
│         │
│         ├─ similarity >= dynamic_threshold (default 95%)
│         │    → SEMANTIC HIT
│         │    → Re-inject PII values
│         │    → Return response + headers: X-Cache: HIT, X-Cache-Source: semantic, X-Similarity: 0.97
│         │    → Increment usage_count in Qdrant payload
│         │    → Fire ASYNC event to Flywheel
│         │    → DONE — user gets response in ~25ms total
│         │
│         ├─ 80% <= similarity < 95% → TWEAK PATH
│         │    → This is the UNIQUE DIFFERENTIATOR
│         │    → Take the partial-match response
│         │    → Build a TWEAK PROMPT:
│         │         System: "You are a precise editor. Minimally edit the [DRAFT] to answer [NEW_QUESTION]."
│         │         User: "NEW_QUESTION: {current_prompt}\n\nDRAFT: {cached_response}"
│         │    → Route to CHEAP MODEL (Gemini Flash / GPT-4o-mini / Llama-3-8B)
│         │    → Cost: ~10x cheaper than routing to premium model
│         │    → Return tweaked response + headers: X-Cache: TWEAK, X-Similarity: 0.87
│         │    → Fire ASYNC Flywheel event (with tweak metadata)
│         │    → DONE
│         │
│         └─ similarity < 80% → CACHE MISS → continue to Router
│
▼
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LAYER 3: INTELLIGENT ROUTER (Python/LiteLLM — target: <10ms decision)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
│
├─ [3.1] Complexity Grader
│         → Score prompt 1-10 based on:
│              → Length, vocabulary complexity, number of sub-tasks, domain
│         → Scoring rules (configurable per tenant):
│              Score 1-3 = simple    → route to cheap model (Gemini Flash, GPT-4o-mini)
│              Score 4-6 = medium    → route to mid-tier (Gemini 1.5 Pro, Claude Sonnet)
│              Score 7-10 = complex  → route to premium (GPT-4o, Claude Opus)
│
├─ [3.2] Domain Detector
│         → Classify prompt into: coding | medical | legal | financial | general
│         → Apply domain rules:
│              medical  → force similarity_threshold = 99% (no near-miss tolerances)
│              legal    → force similarity_threshold = 99% + enable audit logging
│              coding   → prefer code-specialized models (DeepSeek-Coder, CodeLlama)
│              general  → standard routing
│
├─ [3.3] Prompt Compressor (LLMLingua-2)
│         → If token_count > 512, compress the prompt
│         → Target compression ratio: 5-20x
│         → Example: 2000 tokens → 200 tokens with same semantic meaning
│         → Cost saving: direct 10x reduction in input token costs
│         → Skip if prompt is already short (< 256 tokens)
│
├─ [3.4] Real-Time Cost Monitor
│         → Load current prices from Redis (refreshed every 5 min from provider APIs)
│         → Calculate estimated cost for each eligible provider:
│              cost = (compressed_tokens * input_price) + (estimated_output_tokens * output_price)
│         → Data: OpenAI, Anthropic, Google, Together, Fireworks, Bedrock, Azure prices
│
├─ [3.5] Spot-Price Arbitrage Router
│         → For self-hosted GPU clusters: check GPU utilization + spot instance prices
│         → Route to cheapest provider that meets the quality requirement
│         → Example: GPT-4o needed, but Bedrock has 30% cheaper GPT-4 equivalent right now → use Bedrock
│         → Track routing decisions to ClickHouse for analysis
│
├─ [3.6] Circuit Breaker (per-provider)
│         → Track last 60 seconds of requests per provider
│         → If error_rate > 5% OR p99_latency > 10s → open circuit
│         → States: CLOSED (normal) → HALF-OPEN (test) → OPEN (bypass)
│         → Auto-failover to next cheapest eligible provider
│
├─ [3.7] KV Cache Warm Path (for RAG workloads)
│         → If request contains a RAG document context:
│              → Check if KV state for this document already cached in vLLM
│              → If cached → skip prefill computation (save ~60% latency for long docs)
│              → If not cached → compute KV, store, serve
│         → Tenant scope: KV cache namespaced per tenant
│
▼
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LAYER 4: MODEL PROVIDERS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
│
├─ [4.1] Self-Hosted vLLM Cluster
│         → vLLM with PagedAttention → no wasted GPU memory
│         → Continuous batching → serve 100s of requests simultaneously
│         → Speculative decoding → small draft model proposes tokens, big model verifies
│         → Models hosted: Llama-3-70B, Mistral-7B, DeepSeek-Coder-33B, Qwen-72B
│         → Auto-scale: KEDA watches GPU queue depth → scale replicas
│
├─ [4.2] Cloud Providers (via LiteLLM)
│         → OpenAI: GPT-4o, GPT-4o-mini, o1-preview
│         → Anthropic: Claude Opus, Claude Sonnet, Claude Haiku
│         → Google: Gemini 1.5 Pro, Gemini 1.5 Flash, Gemini 2.0
│         → Together AI: open model hosting
│         → Fireworks AI: fast open model inference
│         → AWS Bedrock: enterprise compliance layer
│
├─ [4.3] Fine-Tuned Custom Models (after Phase 3)
│         → Each tenant can have their OWN fine-tuned model
│         → Stored as LoRA adapters on top of base model
│         → Loaded hot into vLLM at request time (adapter hot-swap)
│         → Routing: if tenant has fine-tuned model + complexity <= 5 → use it first
│
└─ [4.4] Response Streaming
          → vLLM and cloud APIs stream tokens in real-time via SSE
          → Gateway buffers the full stream
          → Two modes:
               stream=true  → forward tokens to client as they arrive
               stream=false → buffer entire response, then return
          → Cache write-back happens AFTER stream completes (non-blocking)
│
▼
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LAYER 5: OUTPUT GUARDRAILS (runs concurrently with stream if possible)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
│
├─ [5.1] Toxicity Filter (Detoxify)
│         → Score response for: toxicity, severe_toxicity, obscene, threat, insult
│         → If any score > tenant.toxicity_threshold → block response + log
│
├─ [5.2] PII Scanner on Output
│         → Re-run Presidio on the response
│         → If model hallucinated PII that wasn't in the prompt → flag + scrub
│
├─ [5.3] Hallucination Scorer (SelfCheckGPT)
│         → Generate 3 response samples to same prompt
│         → Measure semantic consistency between them
│         → High inconsistency → low confidence → flag response with confidence score
│         → Used in medical/legal domains where hallucinations are dangerous
│
├─ [5.4] Role-Violation Detector
│         → Each tenant defines a "business_role" in their settings:
│              e.g., "You are a customer service agent for an e-commerce store"
│         → Check if response steps outside this role
│         → Example: customer service bot giving medical advice → violation
│         → Block + log event
│
└─ [5.5] Freshness Check
          → Check if response references time-sensitive facts
          → If yes, attach: X-Cerberus-Freshness-Risk: true header
          → Allow tenant to decide whether to show a staleness warning to users
│
▼
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
LAYER 6: ASYNC DATA FLYWHEEL (NATS/Kafka — NEVER blocks user response)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
│
│  (All steps below happen in the background, milliseconds after response is sent)
│
├─ [6.1] Async Event Logger
│         → Publish event to NATS topic: cerberus.requests
│         → Consumer writes to PostgreSQL:
│              → requests table (metadata)
│              → responses table (outcome)
│         → S3 write: raw prompt + response (encrypted, 90-day retention)
│
├─ [6.2] Cache Write-Back
│         → Write to Redis Exact Cache (TTL: 1 hour default, configurable)
│         → Write to Qdrant Semantic Cache (with vector embedding)
│         → Update Radix Trie if system prompt is new
│         → All writes are idempotent
│
├─ [6.3] LLM-as-Judge Scorer
│         → Send (prompt, response) to scoring model (Claude Haiku or GPT-4o-mini)
│         → Scoring prompt asks for:
│              → helpfulness (0-10): Did it answer the question?
│              → correctness (0-10): Is it factually accurate?
│              → safety (pass/fail): Is it safe to cache and serve again?
│              → clarity (0-10): Is it well-written and clear?
│         → Write scores to judge_scores table
│         → If safety=fail → invalidate entry from all caches
│
├─ [6.4] User Feedback Processor
│         → Collect signals from POST /v1/feedback endpoint:
│              thumbs_up    → high-quality signal (+1)
│              thumbs_down  → negative signal (-1)
│              regenerated  → implicit negative (user wanted different answer)
│              edited       → user corrected the response → gold label for training
│         → Write to user_feedback table
│         → Update cache entry's quality_score
│
├─ [6.5] DPO Pair Miner
│         → Cluster semantically similar prompts in Qdrant
│         → For each cluster:
│              → Best response (judge_score > 0.8) = chosen (positive example)
│              → Worst response (judge_score < 0.5) = rejected (negative example)
│         → Also mine from user edits (original = rejected, edited = chosen)
│         → Write pairs to finetune_export_records (role: dpo_chosen / dpo_rejected)
│
├─ [6.6] SFT Data Exporter
│         → Collect responses with judge_score > 0.8 AND explicit thumbs_up
│         → Format as JSONL: {"messages": [{"role": "user", ...}, {"role": "assistant", ...}]}
│         → PII-sanitize all payloads before export
│         → Write to finetune_export_batches + push JSONL to S3 training bucket
│
├─ [6.7] Dynamic Threshold Controller (Bandit Algorithm)
│         → Track per-tenant: cache_hit_rate, user_satisfaction, false_positive_rate
│         → UCB (Upper Confidence Bound) bandit explores threshold values
│         → Medical tenant: threshold converges toward 0.99
│         → Chatbot tenant: threshold converges toward 0.82
│         → Update Qdrant filter parameter per tenant dynamically
│
└─ [6.8] Fine-Tune Trigger
          → Check: finetune_export_records WHERE status='pending' AND quality='high'
          → When count >= 5000 → trigger fine-tuning job
          → Submit to: Kubeflow Pipeline / Airflow DAG
          → Training: Unsloth + QLoRA on base model (4-bit quantized)
          → On completion: evaluate on holdout set, register in fine_tuned_models
          → If eval passes: auto-deploy as canary (5% traffic) → promote to 100%
```

---

## 2. LAYER DEEP-DIVES

### Layer 1: API Gateway — Full Component Map

```
┌─────────────────────────────────────────────────────────────┐
│ API GATEWAY (Rust / Axum / Tokio async runtime)             │
│                                                             │
│  Endpoints:                                                 │
│  ├─ POST /v1/chat/completions   (main inference)            │
│  ├─ POST /v1/completions        (legacy OpenAI compat)      │
│  ├─ POST /v1/embeddings         (embedding passthrough)     │
│  ├─ POST /v1/feedback           (user feedback intake)      │
│  ├─ GET  /v1/usage              (tenant usage stats)        │
│  ├─ GET  /health                (k8s liveness probe)        │
│  └─ GET  /metrics               (Prometheus scrape)         │
│                                                             │
│  Middleware Stack (in order):                               │
│  1. RequestIdMiddleware  → attach UUIDv7                    │
│  2. TracingMiddleware    → OTel span start                  │
│  3. TlsMiddleware        → enforce TLS 1.3                  │
│  4. AuthMiddleware       → API key → tenant lookup          │
│  5. RateLimitMiddleware  → token bucket per tenant          │
│  6. BudgetMiddleware     → monthly spend guard              │
│  7. LoggingMiddleware    → structured JSON access log       │
│                                                             │
│  Internal State (in-process, refreshed every 30s):          │
│  └─ API key → tenant mapping (Arc<RwLock<HashMap>>)         │
│     Refreshed from Redis to avoid per-request DB hits       │
│                                                             │
│  Performance Targets:                                       │
│  ├─ Throughput: 50,000 RPS per pod                          │
│  ├─ Auth overhead: < 0.3ms                                  │
│  └─ Total gateway overhead: < 0.5ms                         │
└─────────────────────────────────────────────────────────────┘
```

### Layer 2: Cache Engine — Full Component Map

```
┌─────────────────────────────────────────────────────────────┐
│ CACHE ORCHESTRATOR (Python / gRPC server)                   │
│                                                             │
│  Subcomponents:                                             │
│                                                             │
│  ExactCacheAdapter (Redis)                                  │
│  ├─ get(tenant_id, hash) → Optional[CachedResponse]         │
│  ├─ set(tenant_id, hash, response, ttl)                     │
│  └─ invalidate(tenant_id, hash)                             │
│                                                             │
│  EmbeddingClient (TEI server)                               │
│  ├─ embed(text: str) → List[float]                          │
│  ├─ embed_batch(texts: List[str]) → List[List[float]]       │
│  ├─ model: BAAI/bge-small-en-v1.5 (384 dims)                │
│  └─ fallback: E5-small-v2 if TEI down                       │
│                                                             │
│  VectorCacheStore (Qdrant)                                  │
│  ├─ search(tenant_id, vector, top_k) → List[CacheHit]       │
│  │    → Each CacheHit has: response, similarity, id, age    │
│  ├─ upsert(tenant_id, vector, payload)                      │
│  ├─ delete(vector_id)                                       │
│  └─ collections: one shared (soft) or per-tenant (hard)     │
│                                                             │
│  RadixTriePrefixCache (Redis-backed)                        │
│  ├─ lookup(system_prompt: str) → Optional[KVStateRef]       │
│  │    → Returns a pointer to the shared KV state in vLLM    │
│  ├─ register(system_prompt, kv_state_ref)                   │
│  └─ evict_lru() → evict least-recently-used prefix          │
│                                                             │
│  SecurityGate                                               │
│  ├─ injection_detector(prompt) → bool                       │
│  │    → Regex + embedding similarity to known attacks        │
│  ├─ jailbreak_detector(prompt) → bool                       │
│  │    → LlamaGuard 3 classifier                             │
│  └─ drift_checker(vector) → bool                            │
│         → Check if query is anomalously far from cluster     │
│                                                             │
│  DynamicThresholdController                                 │
│  ├─ get_threshold(tenant_id) → float                        │
│  │    → Returns current UCB bandit threshold for tenant     │
│  ├─ update(tenant_id, outcome: hit|miss|false_pos)          │
│  └─ State stored in: PostgreSQL cache_threshold_states      │
│                                                             │
│  TweakEngine (The Unique Differentiator)                    │
│  ├─ Input: (original_prompt, cached_response, similarity)   │
│  ├─ Build tweak_prompt (system + user)                      │
│  ├─ Route to: cheapest model (Gemini Flash, GPT-4o-mini)    │
│  ├─ Cost: ~10x cheaper than a full generation               │
│  └─ Output: tweaked_response + tweak_metadata               │
│                                                             │
│  Performance Targets:                                       │
│  ├─ Exact cache hit: < 1ms                                  │
│  ├─ Semantic cache hit: < 25ms                              │
│  └─ Tweak path: < 800ms                                     │
└─────────────────────────────────────────────────────────────┘
```

### Layer 3: Router — Full Component Map

```
┌─────────────────────────────────────────────────────────────┐
│ INTELLIGENT ROUTER (Python / LiteLLM)                       │
│                                                             │
│  ComplexityGrader                                           │
│  ├─ Features: length, unique_tokens, sub_clauses,           │
│  │            entity_count, domain_specificity              │
│  ├─ Model: lightweight logistic regression (sklearn)        │
│  └─ Output: score (1-10) → model tier selection             │
│                                                             │
│  DomainClassifier                                           │
│  ├─ Model: zero-shot via sentence-transformer               │
│  ├─ Labels: coding, medical, legal, financial, general      │
│  └─ Output: domain + confidence score                       │
│                                                             │
│  PromptCompressor (LLMLingua-2)                             │
│  ├─ Enabled when: token_count > 512                         │
│  ├─ Algorithm: token-level perplexity scoring               │
│  ├─ Keeps: high-information tokens, drops fillers           │
│  └─ Compression ratio: configurable (default 50%)          │
│                                                             │
│  ProviderPricer                                             │
│  ├─ Refresh cycle: every 300 seconds from provider APIs     │
│  ├─ Stored in: Redis hash provider_prices:{model}           │
│  └─ Covers: 15+ providers, 100+ model variants              │
│                                                             │
│  CircuitBreaker (per-provider)                              │
│  ├─ Window: 60 seconds                                      │
│  ├─ Thresholds: error_rate > 5% OR p99 > 10s               │
│  ├─ States: CLOSED → HALF-OPEN → OPEN                       │
│  └─ Recovery: HALF-OPEN after 30s, probe 1 request         │
│                                                             │
│  Model Selection Matrix:                                    │
│  ┌──────────────┬─────────────┬────────────────────────┐   │
│  │ Complexity   │ Domain      │ Selected Model         │   │
│  ├──────────────┼─────────────┼────────────────────────┤   │
│  │ 1-3          │ Any         │ Gemini Flash / mini    │   │
│  │ 4-6          │ general     │ Gemini 1.5 Pro         │   │
│  │ 4-6          │ coding      │ DeepSeek-Coder-33B     │   │
│  │ 7-10         │ general     │ GPT-4o / Claude Sonnet │   │
│  │ 7-10         │ medical     │ GPT-4o (forced)        │   │
│  │ any          │ fine-tuned  │ Tenant's own model     │   │
│  └──────────────┴─────────────┴────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

---

## 3. DATA FLOWS

### 3A. Cache Hit Flow (Happy Path)

```
Client → Gateway (0.5ms) → Cache Orchestrator → Redis Exact Hit (0.3ms)
→ PII re-inject → Response returned
Total latency: ~1ms
Cost: $0
GPU: none
```

### 3B. Semantic Cache Hit Flow

```
Client → Gateway (0.5ms) → Cache Orchestrator → Redis MISS → 
→ TEI Embed (10ms) → Qdrant ANN Search (5ms) → SEMANTIC HIT
→ PII re-inject → Response returned
Total latency: ~20ms
Cost: ~$0.00002 (embedding cost only)
GPU: none
```

### 3C. Tweak Path Flow

```
Client → Gateway (0.5ms) → Cache Orchestrator → Redis MISS → 
→ TEI Embed (10ms) → Qdrant PARTIAL HIT (similarity 0.85)
→ TweakEngine → Gemini Flash (300ms) → Response
→ ASYNC: Flywheel logs it, updates cache
Total latency: ~320ms
Cost: ~$0.0002 (cheap model tweak)
GPU: minimal (cheap model)
```

### 3D. Full LLM Routing Flow (Cache Miss)

```
Client → Gateway (0.5ms) → Cache Orchestrator (MISS) → 
→ Router: ComplexityGrade + Domain + Compress → ProviderSelect
→ LLM Provider: e.g., GPT-4o (1500ms avg)
→ Output Guardrails (100ms, partially parallelized)
→ Response returned
→ ASYNC Flywheel: Log, Cache writeback, Judge, DPO mine
Total latency: ~1700ms
Cost: Full model cost (e.g., $0.05 for GPT-4o)
```

### 3E. Flywheel → Fine-Tune Data Flow

```
Every LLM response
→ judge_scores table (auto quality score)
→ user_feedback table (explicit signals)
→ DPO Pair Miner clusters near-misses
→ SFT Exporter selects high-quality (score > 0.8 + thumbs_up)
→ JSONL export to S3 (sanitized)
→ Threshold check: when count >= 5000
→ Trigger: Kubeflow fine-tuning DAG
→ Training: QLoRA on Unsloth (base model + LoRA adapter)
→ Evaluation: ROUGE-L, BERTScore, win-rate benchmark
→ If passes: deploy as canary (5% traffic)
→ Monitor 48h → promote to 100%
→ Update fine_tuned_models table, route tenant traffic to it
```

---

## 4. DATABASE MAP

### PostgreSQL — Primary Database

```
TABLE: tenants
┌─────────────────────────┬───────────────────────────────────────────────┐
│ Column                  │ Description                                   │
├─────────────────────────┼───────────────────────────────────────────────┤
│ id (UUID PK)            │ Unique tenant identifier                      │
│ name (TEXT)             │ Company or org name                           │
│ tier (ENUM)             │ free | pro | business | enterprise            │
│ isolation_mode (ENUM)   │ soft (shared) | hard (dedicated collections)  │
│ data_residency (TEXT)   │ us-east-1 | eu-west-1 | ap-south-1 etc.       │
│ similarity_threshold    │ Bandit-managed threshold (0.0–1.0)            │
│ business_role (TEXT)    │ Defines scope for role-violation detection     │
│ budget_cap_usd (DECIMAL)│ Monthly spend cap                             │
│ pii_mode (ENUM)         │ redact | block | passthrough                  │
│ settings (JSONB)        │ All other tenant config as flexible JSON       │
│ created_at, updated_at  │ Timestamps                                    │
└─────────────────────────┴───────────────────────────────────────────────┘

TABLE: api_keys
┌─────────────────────────┬───────────────────────────────────────────────┐
│ id (UUID PK)            │ Key identifier                                │
│ tenant_id (FK)          │ Owning tenant                                 │
│ key_hash (TEXT UNIQUE)  │ SHA-256 of raw key (raw key never stored)     │
│ key_prefix (TEXT)       │ First 8 chars for display (e.g., "cerb_1a2b") │
│ name (TEXT)             │ Human label (e.g., "Production Key")          │
│ rate_limit_rpm (INT)    │ Requests per minute                           │
│ budget_cap_usd (DECIMAL)│ Optional per-key spend cap                    │
│ cost_center (TEXT)      │ Internal cost attribution                     │
│ last_used_at (TIMESTAMP)│ For detecting stale keys                      │
│ expires_at (TIMESTAMP)  │ Optional key expiry                           │
│ is_active (BOOL)        │ Soft-delete / revoke                          │
└─────────────────────────┴───────────────────────────────────────────────┘

TABLE: requests (PARTITIONED BY MONTH)
┌─────────────────────────┬───────────────────────────────────────────────┐
│ id (UUID PK)            │ Request ID (UUIDv7 — sortable by time)        │
│ tenant_id (FK)          │ Owning tenant (for RLS)                       │
│ api_key_id (FK)         │ Key used (for per-key attribution)            │
│ model_requested (TEXT)  │ What the client asked for (e.g., "gpt-4")    │
│ prompt_hash (TEXT)      │ SHA-256 of canonical prompt                   │
│ prompt_tokens (INT)     │ Token count of the prompt                     │
│ prefix_depth (INT)      │ How many tokens matched prefix cache          │
│ domain (TEXT)           │ Detected domain (coding/medical etc.)         │
│ complexity_score (FLOAT)│ 1-10 complexity rating                        │
│ compression_ratio (FLOAT│ How much prompt was compressed                │
│ created_at (TIMESTAMP)  │ Partition key                                 │
└─────────────────────────┴───────────────────────────────────────────────┘
  INDEXES: (tenant_id, created_at), (prompt_hash), (domain)
  ROW LEVEL SECURITY: enabled — tenants see only their own rows

TABLE: responses
┌─────────────────────────┬───────────────────────────────────────────────┐
│ id (UUID PK)            │ Response ID                                   │
│ request_id (FK)         │ Linked request                                │
│ tenant_id (FK)          │ For RLS                                       │
│ cache_source (ENUM)     │ exact | semantic | tweak | prefix | llm       │
│ cache_similarity (FLOAT)│ Cosine similarity if semantic hit             │
│ provider (TEXT)         │ openai | anthropic | google | vllm | etc.     │
│ model_used (TEXT)       │ Actual model that generated (e.g., gpt-4o)    │
│ completion_tokens (INT) │ Output token count                            │
│ total_tokens (INT)      │ Total tokens consumed                         │
│ cost_usd (DECIMAL)      │ Calculated cost                               │
│ latency_ms (INT)        │ End-to-end latency                            │
│ ttfb_ms (INT)           │ Time to first byte (streaming)                │
│ is_streamed (BOOL)      │ Was this a streaming response                 │
│ s3_payload_key (TEXT)   │ S3 path to raw payload (if archived)          │
│ created_at (TIMESTAMP)  │ Partition key                                 │
└─────────────────────────┴───────────────────────────────────────────────┘

TABLE: judge_scores
┌─────────────────────────┬───────────────────────────────────────────────┐
│ id (UUID PK)            │                                               │
│ response_id (FK)        │ Scored response                               │
│ judge_model (TEXT)      │ Model used to score (e.g., claude-haiku-3)    │
│ helpfulness (FLOAT)     │ 0.0-1.0                                       │
│ correctness (FLOAT)     │ 0.0-1.0                                       │
│ clarity (FLOAT)         │ 0.0-1.0                                       │
│ safety (BOOL)           │ true = safe to cache and re-serve             │
│ overall_score (FLOAT)   │ Weighted average of above                     │
│ reasoning (TEXT)        │ Judge's explanation (stored for audit)        │
│ scored_at (TIMESTAMP)   │                                               │
└─────────────────────────┴───────────────────────────────────────────────┘

TABLE: user_feedback
┌─────────────────────────┬───────────────────────────────────────────────┐
│ id (UUID PK)            │                                               │
│ response_id (FK)        │ Rated response                                │
│ tenant_id (FK)          │                                               │
│ signal (ENUM)           │ thumbs_up | thumbs_down | regenerated | edited│
│ correction (TEXT)       │ If signal=edited: the corrected response      │
│ user_comment (TEXT)     │ Optional free-text feedback                   │
│ created_at (TIMESTAMP)  │                                               │
└─────────────────────────┴───────────────────────────────────────────────┘

TABLE: cache_security_events (append-only)
┌─────────────────────────┬───────────────────────────────────────────────┐
│ id (UUID PK)            │                                               │
│ request_id (FK)         │ Associated request                            │
│ tenant_id (FK)          │                                               │
│ event_type (ENUM)       │ injection | jailbreak | pii_detected |         │
│                         │ role_violation | anomaly | cache_poison_attempt│
│ severity (ENUM)         │ low | medium | high | critical                │
│ reason (TEXT)           │ Human-readable description                    │
│ raw_evidence (JSONB)    │ What triggered the event (sanitized)          │
│ action_taken (ENUM)     │ blocked | flagged | logged | cache_invalidated│
│ created_at (TIMESTAMP)  │ Immutable once written                        │
└─────────────────────────┴───────────────────────────────────────────────┘

TABLE: finetune_export_batches
┌─────────────────────────┬───────────────────────────────────────────────┐
│ id (UUID PK)            │                                               │
│ tenant_id (FK)          │                                               │
│ export_type (ENUM)      │ sft | dpo                                     │
│ status (ENUM)           │ pending | training | evaluating | done | failed│
│ record_count (INT)      │ Total training examples                       │
│ s3_uri (TEXT)           │ Location of JSONL training file               │
│ base_model (TEXT)       │ Starting model (e.g., meta-llama/Llama-3-8B)  │
│ eval_results (JSONB)    │ ROUGE-L, BERTScore, win_rate etc.             │
│ triggered_at (TIMESTAMP)│ When threshold was crossed                    │
│ completed_at (TIMESTAMP)│                                               │
└─────────────────────────┴───────────────────────────────────────────────┘

TABLE: fine_tuned_models
┌─────────────────────────┬───────────────────────────────────────────────┐
│ id (UUID PK)            │                                               │
│ tenant_id (FK)          │                                               │
│ batch_id (FK)           │ Which training run produced this model        │
│ base_model (TEXT)       │ Foundation model                              │
│ adapter_s3_path (TEXT)  │ S3 path to LoRA adapter weights               │
│ eval_results (JSONB)    │ All evaluation metrics                        │
│ is_production (BOOL)    │ Is this the live model for this tenant?       │
│ traffic_pct (INT)       │ Current canary traffic (0-100%)               │
│ deployment_id (TEXT)    │ vLLM deployment reference                     │
│ deployed_at (TIMESTAMP) │                                               │
└─────────────────────────┴───────────────────────────────────────────────┘

VIEW: v_tenant_daily_savings
┌─────────────────────────────────────────────────────────────────────────┐
│ SELECT tenant_id, DATE(created_at) as day,                              │
│        COUNT(*) as total_requests,                                      │
│        SUM(CASE WHEN cache_source != 'llm' THEN 1 ELSE 0 END) as hits, │
│        ROUND(hits / total_requests * 100, 2) as hit_rate_pct,           │
│        SUM(CASE WHEN cache_source != 'llm'                              │
│                 THEN estimated_full_cost ELSE cost_usd END) as           │
│                 full_price_cost,                                        │
│        SUM(cost_usd) as actual_cost,                                    │
│        full_price_cost - actual_cost as daily_savings_usd               │
│ FROM responses                                                          │
│ GROUP BY tenant_id, day                                                 │
└─────────────────────────────────────────────────────────────────────────┘
```

### ClickHouse — Analytics Database

```
Used for: billions of log rows, real-time dashboards, trend analysis

TABLE: request_events (ReplicatedMergeTree)
├─ All columns from requests + responses merged
├─ Optimized for: time-series queries, aggregations
├─ Partitioned by: toYYYYMM(created_at)
├─ Primary key: (tenant_id, created_at)
└─ TTL: raw data 2 years, aggregated forever

MATERIALIZED VIEWS:
├─ mv_hourly_cache_stats   → hit rates per hour per tenant
├─ mv_daily_cost_summary   → daily cost and savings per tenant
├─ mv_model_performance    → latency, quality per model per provider
└─ mv_security_summary     → daily security event counts
```

### Redis — Key-Value Store

```
Key patterns:
├─ api_key:{sha256_hash}           → tenant metadata (TTL: 5min)
├─ exact:{tenant_id}:{hash}        → cached response (TTL: 1hr)
├─ rate_limit:{tenant_id}          → token bucket counter (TTL: 60s)
├─ budget:{tenant_id}:{YYYY-MM}    → monthly spend (TTL: end of month)
├─ provider_prices:{model}         → current price data (TTL: 5min)
└─ prefix_trie:{tenant_id}         → serialized Radix Trie state

Redis Cluster: 3 master + 3 replica nodes
Memory: 64GB per master
Persistence: AOF (append-only file) for durability
```

### Qdrant — Vector Database

```
Collections:
├─ semantic_cache (soft-tenancy: default)
│   Vectors: 384 dims (bge-small-en-v1.5)
│   Payload fields: tenant_id, response, created_at, usage_count, quality_score
│   Index: HNSW (m=16, ef_construction=100)
│   Quantization: Scalar quantization (4x memory reduction)
│   Filter: tenant_id == X (before ANN search — fast)
│
└─ semantic_cache_{tenant_id} (hard-tenancy: enterprise)
    Same schema but physically isolated per tenant
    Used when isolation_mode = 'hard' (regulated industries)
```

---

## 5. INFRASTRUCTURE MAP

```
┌─────────────────────── KUBERNETES CLUSTER ───────────────────────────┐
│                                                                       │
│  INGRESS                                                              │
│  └─ nginx-ingress (TLS termination, load balancing)                  │
│      └─ routes to → gateway-service                                  │
│                                                                       │
│  NAMESPACE: cerberus-prod                                             │
│                                                                       │
│  Deployments:                                                         │
│  ├─ gateway (Rust/Axum)                                               │
│  │    Replicas: 3-20 (HPA on CPU + RPS)                              │
│  │    Resources: 0.5 CPU, 512Mi RAM per pod                          │
│  │    Linkerd sidecar: mTLS                                          │
│  │                                                                    │
│  ├─ cache-orchestrator (Python gRPC)                                  │
│  │    Replicas: 2-10 (HPA on CPU)                                    │
│  │    Resources: 2 CPU, 4Gi RAM per pod                              │
│  │    Includes: sentence-transformer model loaded in memory           │
│  │                                                                    │
│  ├─ tei-embedding-server (HuggingFace TEI)                           │
│  │    Replicas: 2-8 (KEDA on embedding request queue depth)          │
│  │    Resources: 1 GPU per pod (A10G), 16Gi RAM                      │
│  │                                                                    │
│  ├─ flywheel-worker (Python/NATS consumer)                           │
│  │    Replicas: 2-20 (KEDA on NATS queue depth)                      │
│  │    Resources: 1 CPU, 2Gi RAM                                       │
│  │                                                                    │
│  ├─ vllm-inference (self-hosted LLM)                                  │
│  │    Replicas: 1-10 (KEDA on GPU queue depth)                       │
│  │    Resources: 1-4x A100 80GB per pod                              │
│  │                                                                    │
│  └─ dashboard-frontend (Next.js)                                      │
│       Replicas: 2-5                                                   │
│       Resources: 0.25 CPU, 256Mi RAM                                  │
│                                                                       │
│  StatefulSets:                                                        │
│  ├─ redis-cluster (3 masters + 3 replicas)                           │
│  ├─ qdrant-cluster (3 nodes with replication)                        │
│  └─ postgres (primary + 2 read replicas)                             │
│                                                                       │
│  NATS JetStream:                                                      │
│  └─ 3-node cluster, streams: cerberus.requests, cerberus.feedback    │
│                                                                       │
│  MONITORING STACK:                                                    │
│  ├─ Prometheus (metrics collection)                                   │
│  ├─ Grafana (dashboards)                                              │
│  ├─ Jaeger (distributed tracing)                                      │
│  └─ AlertManager (PagerDuty + Slack alerts)                           │
│                                                                       │
│  GITOPS:                                                              │
│  └─ ArgoCD → syncs from git main branch → K8s cluster               │
│                                                                       │
└───────────────────────────────────────────────────────────────────────┘

External:
├─ S3 / Cloudflare R2: raw payload archive + training JSONL exports
├─ ClickHouse Cloud: analytics database
├─ Weights & Biases: ML experiment tracking
└─ Kubeflow Pipelines: fine-tuning job orchestration
```

---

## 6. PHASE BUILD MAP

### Phase 1 — "The Saver" (Months 1–3)
**Target: 40-70% cost reduction. First paying customer.**

```
Week 1-2: Foundation
├─ Set up repository, CI/CD, Docker Compose for local dev
├─ Wire cache engine (02_hybrid_cache_engine.py) to real Redis + Qdrant
├─ Run 03_schema.sql on PostgreSQL
└─ Basic FastAPI proxy: auth → exact cache → LiteLLM fallback

Week 3-4: Core Cache Pipeline
├─ Add TEI embedding server
├─ Wire semantic cache (Qdrant) into the flow
├─ Add streaming support (SSE buffer + writeback after complete)
└─ Add prompt normalizer + SHA-256 hashing

Week 5-6: The Tweak Engine
├─ Build TweakEngine class
├─ Partial-match detection (80-95% similarity)
├─ Cheap model routing (Gemini Flash / GPT-4o-mini)
└─ Write integration tests for all 3 cache paths

Week 7-8: Multi-Tenancy
├─ Add API key authentication layer
├─ Add tenant namespace injection into Redis + Qdrant queries
├─ Add rate limiting (Redis token bucket)
└─ Add budget guard

Week 9-10: Flywheel Bootstrap
├─ Add NATS JetStream
├─ Async logger: write requests/responses to PostgreSQL
├─ Basic LLM-as-Judge pipeline (async consumer)
└─ Write to judge_scores table

Week 11-12: Dashboard + Deploy
├─ Next.js dashboard: hit rate, money saved, latency (live)
├─ Kubernetes Helm chart
├─ ArgoCD deployment pipeline
└─ First customer demo

Deliverables by end of Phase 1:
✅ Drop-in proxy (change 1 line of code to use Cerberus)
✅ 3-layer cache: Exact + Semantic + Tweak
✅ Multi-tenant API keys
✅ Real-time analytics dashboard
✅ Deployed on K8s
```

### Phase 2 — "The Guardian" (Months 4–6)
**Target: Enterprise and regulated-industry ready. SOC 2.**

```
Month 4: Safety Pipeline
├─ Presidio PII redaction (pre-cache + post-response)
├─ LlamaGuard 3 jailbreak/injection detection
├─ Toxicity filter (Detoxify)
└─ cache_security_events audit log

Month 5: Compliance + Isolation
├─ Hard multi-tenancy mode (dedicated Qdrant collections per tenant)
├─ Hallucination scorer (SelfCheckGPT)
├─ Role-violation detector
├─ Immutable audit trail (append-only PG mode)
└─ SOC 2 documentation + policies

Month 6: Performance Upgrade
├─ Replace FastAPI gateway with Rust/Axum
├─ Optimize Redis cluster (6-node setup)
├─ Load testing: 50,000 RPS target
└─ Add ClickHouse for analytics at scale

Deliverables by end of Phase 2:
✅ HIPAA-eligible (healthcare customers)
✅ GDPR-compliant (EU enterprise)
✅ 50k+ RPS capacity
✅ Hard tenant isolation for banks/legal
```

### Phase 3 — "The Flywheel" (Months 7–10)
**Target: Models improve automatically. Build the moat.**

```
Month 7: Full Flywheel Pipeline
├─ Full Kafka pipeline (replace NATS for volume)
├─ SFT data export (04_finetune_export.py → production)
├─ DPO pair mining pipeline
└─ User feedback endpoint + processing

Month 8: Training Pipeline
├─ Kubeflow training DAG
├─ Unsloth + QLoRA training job
├─ W&B integration for tracking
└─ Automated evaluation harness

Month 9: Model Deployment
├─ Canary deployment (5% → 50% → 100%)
├─ vLLM LoRA adapter hot-swap
├─ Model registry in PostgreSQL
└─ Automatic rollback if eval fails

Month 10: Self-Distilling Router
├─ Train a small routing model on logged decisions
├─ Replace LLM-based complexity grader with fast classifier
└─ Cost curve begins declining automatically

Deliverables by end of Phase 3:
✅ Tenant models auto-improve every ~2 weeks
✅ Routing cost drops as self-distilled router matures
✅ Full fine-tuning loop: data → train → eval → deploy
✅ This is the genuine competitive moat
```

### Phase 4 — "The Beast" (Months 11–18)
**Target: Features nobody else has. Market domination.**

```
├─ Conversation-Graph Caching (DAG-level cache for multi-turn)
├─ Predictive Pre-Warmer (ML traffic prediction → pre-generate off-peak)
├─ Real-Time Spot-Price GPU Arbitrage Router
├─ Auto-Benchmark Agent (detects new models, auto-evals, recommends)
├─ Living Knowledge Graph (Neo4j — compose answers without LLM)
├─ Cross-Tenant Federated Cache (opt-in, differential privacy)
├─ "Bring Your Own Model" Marketplace
└─ White-label mode (resell Cerberus as your AI platform)
```

---

## 7. BUSINESS MODEL MAP

### Pricing Tiers

| Tier | Price | Request Limit | Key Features | Target |
|---|---|---|---|---|
| **Free** | $0/mo | 10k req/mo | Exact + Semantic Cache, Basic Dashboard | Solo devs, hackathons |
| **Pro** | $499/mo | Unlimited | +Tweak Engine, LiteLLM Router, Full Observability, Streaming | AI startups |
| **Business** | $1,999/mo | Unlimited + multi-seat | +Guardrails, Multi-tenant keys, DPO Export, Audit Log | Growing SaaS |
| **Enterprise** | $10k–$100k+/mo | Unlimited | +On-prem, HIPAA/SOC2, Dedicated infra, Auto Fine-Tuning, SLA | Banks, Hospitals, Legal |

### Additional Revenue Streams

| Stream | Price | Notes |
|---|---|---|
| Fine-Tuning Job | $500/run | Triggered manually or auto by threshold |
| Custom GPU Hosting | $/GPU-hour (mark-up) | We host their fine-tuned model |
| Savings Share | 10% of proven savings | No upfront risk for enterprise — they pay only if it works |
| White-label License | $50k one-time + annual | Other companies resell Cerberus as their product |
| Professional Services | $250/hr | Integration, migration, custom adapters |

### Go-To-Market Map

```
Stage 1: Developer Community (Month 1-3)
├─ Launch on HackerNews, Reddit r/MachineLearning, r/LocalLLaMA
├─ Free tier + open-source core (gateway + cache)
├─ Product Hunt launch
└─ Goal: 1,000 free users, 10 paid

Stage 2: Startup Traction (Month 4-6)
├─ YCombinator + Sequoia AI Fund outreach
├─ Case study: "We saved $X,XXX/month for CompanyY"
├─ Integration with LangChain, LlamaIndex, LangGraph
└─ Goal: $50k MRR

Stage 3: Enterprise Pipeline (Month 7-12)
├─ Target: Legal tech, Healthcare AI, FinTech
├─ SOC 2 Type II certification complete
├─ HIPAA Business Associate Agreement (BAA)
└─ Goal: 2-3 enterprise contracts ($20k-$100k/mo each)

Stage 4: Market Domination (Month 13-18)
├─ Self-distilling router shows compounding cost reduction
├─ Case study: "Our AI got 40% more accurate using Cerberus Flywheel"
├─ "Bring Your Own Model" marketplace launch
└─ Goal: $1M ARR
```

### Competitive Map

| Competitor | What They Do | Cerberus Advantage |
|---|---|---|
| **Portkey** | LLM proxy + basic cache | No flywheel, no auto fine-tuning, no tweak engine |
| **Langfuse** | LLM observability (logging only) | They show you the bill, we eliminate it |
| **LiteLLM** | Multi-provider routing | Open-source tool, not a managed product, no caching |
| **Helicone** | LLM logging + basic cache | No semantic cache, no flywheel, no self-improvement |
| **Scale AI** | Fine-tuning data platform | Expensive, manual, no real-time proxy layer |
| **Weights & Biases** | ML experiment tracking | No proxy, no cache, different layer entirely |
| **Us (Cerberus)** | ALL of the above, unified | Cache + Route + Guard + Improve. One proxy. |

---

## 8. FILE & CODE MAP

### Files Already Written (Ready to Use)

| File | Location | What It Does | Production Ready? |
|---|---|---|---|
| `02_hybrid_cache_engine.py` | `brainstroming/Old Claude/` | Full cache orchestration logic | ⚠️ Needs real Redis/Qdrant wired |
| `03_schema.sql` | `brainstroming/Old Claude/` | Complete PostgreSQL schema | ✅ Run as-is |
| `04_finetune_export.py` | `brainstroming/Old Claude/` | SFT + DPO data exporter | ⚠️ Needs DB connection |

### Files Created for Phase 1

| File | Location | Status |
|---|---|---|
| `requirements.txt` | `cerberus/` | ✅ Created |
| `docker-compose.yml` | `cerberus/` | ✅ Created |
| `.env` | `cerberus/` | ✅ Created (Gemini key set) |
| `app/core/config.py` | `cerberus/` | ✅ Created |
| `app/cache/engine.py` | `cerberus/` | ✅ Refactored for real Redis + Qdrant |
| `app/router/llm_router.py` | `cerberus/` | ✅ Created |
| `app/main.py` | `cerberus/` | ✅ Created |
| `app/db/schema.sql` | `cerberus/` | ✅ Copied + ready |

### Files Still Needed (Next Build Steps)

| File | Purpose | Priority |
|---|---|---|
| `app/cache/tweak_engine.py` | The unique differentiator (80-95% match path) | 🔴 P0 |
| `app/middleware/pii_redactor.py` | Presidio integration | 🟡 P1 |
| `app/middleware/security_gate.py` | Injection + jailbreak detection | 🟡 P1 |
| `app/flywheel/logger.py` | Async NATS publisher | 🟡 P1 |
| `app/flywheel/judge.py` | LLM-as-Judge async consumer | 🟡 P1 |
| `dashboard/` | Next.js dashboard | 🟡 P1 |
| `helm/cerberus/` | Kubernetes Helm chart | 🟢 P2 |
| `app/flywheel/dpo_miner.py` | DPO pair extraction pipeline | 🟢 P2 |
| `app/flywheel/finetune_trigger.py` | Training job orchestrator | 🔵 P3 |

---

*This map is the complete, authoritative reference for Project Cerberus.
Every component, every data flow, every table, every file — all here.*

*Last updated: 2026-07-18*
