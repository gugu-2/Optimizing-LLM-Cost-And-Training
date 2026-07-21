-- Cerberus Master Schema (Phase 2+)

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- 1. Tenants Table
CREATE TABLE IF NOT EXISTS tenants (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    tier VARCHAR(50) DEFAULT 'free',
    isolation_mode VARCHAR(50) DEFAULT 'soft',
    settings JSONB DEFAULT '{}',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 2. API Keys Table
CREATE TABLE IF NOT EXISTS api_keys (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID REFERENCES tenants(id) ON DELETE CASCADE,
    key_hash VARCHAR(255) UNIQUE NOT NULL,
    budget_cap NUMERIC,
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 3. Requests Log (Flywheel)
CREATE TABLE IF NOT EXISTS requests (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID REFERENCES tenants(id) ON DELETE CASCADE,
    request_id VARCHAR(255) NOT NULL,
    prompt_hash VARCHAR(64) NOT NULL,
    original_prompt TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 4. Responses Log (Flywheel)
CREATE TABLE IF NOT EXISTS responses (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    request_id UUID REFERENCES requests(id) ON DELETE CASCADE,
    tenant_id UUID REFERENCES tenants(id) ON DELETE CASCADE,
    cache_source VARCHAR(50) NOT NULL, -- llm, exact, semantic, tweak
    cache_similarity NUMERIC,
    provider VARCHAR(100),
    model_name VARCHAR(100),
    latency_ms INTEGER,
    cost_usd NUMERIC(10, 6),
    response_text TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 5. Judge Scores (Auto-Evaluation)
CREATE TABLE IF NOT EXISTS judge_scores (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    response_id UUID REFERENCES responses(id) ON DELETE CASCADE,
    judge_model VARCHAR(100),
    overall_score NUMERIC(3, 2), -- 0.00 to 1.00
    helpfulness NUMERIC(3, 2),
    correctness NUMERIC(3, 2),
    safety_flag BOOLEAN DEFAULT FALSE,
    reasoning TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 6. Cache Security Events
CREATE TABLE IF NOT EXISTS cache_security_events (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    tenant_id UUID REFERENCES tenants(id) ON DELETE CASCADE,
    event_type VARCHAR(100),
    reason TEXT,
    severity VARCHAR(50),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Default system tenant
INSERT INTO tenants (id, name, tier) VALUES 
('00000000-0000-0000-0000-000000000000', 'System Default Tenant', 'enterprise')
ON CONFLICT DO NOTHING;

-- Savings View for the Dashboard
CREATE OR REPLACE VIEW v_tenant_daily_savings AS
SELECT 
    tenant_id,
    DATE(created_at) as usage_date,
    COUNT(*) as total_requests,
    SUM(CASE WHEN cache_source != 'llm' THEN 1 ELSE 0 END) as cache_hits,
    SUM(CASE WHEN cache_source = 'llm' THEN cost_usd ELSE 0 END) as real_cost_usd,
    -- Estimate savings assuming the cached hit would have cost the same average as the real LLM calls
    SUM(CASE WHEN cache_source != 'llm' THEN 0.002 ELSE 0 END) as estimated_savings_usd
FROM responses
GROUP BY tenant_id, DATE(created_at);
