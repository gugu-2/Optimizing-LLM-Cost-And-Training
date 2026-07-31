import pytest
import asyncio
from app.jepa.predictor import jepa_predictor, JEPAPredictor, LATENT_DIM

def test_jepa_latent_encoding():
    """Test normalized 64-dim latent vector encoding."""
    prompt = "How do I build a Docker container for Python?"
    vec = jepa_predictor.encode_latent(prompt)
    
    assert len(vec) == LATENT_DIM
    # Check L2 normalization (sum of squares = 1.0)
    norm_sq = sum(v * v for v in vec)
    assert abs(norm_sq - 1.0) < 1e-4

def test_jepa_latent_target_prediction():
    """Test JEPA non-generative target embedding prediction."""
    prompt = "Explain quantum computing basics"
    context_vec = jepa_predictor.encode_latent(prompt)
    
    target_vec = jepa_predictor.predict_latent_target(context_vec, action_hint="next_step")
    assert len(target_vec) == LATENT_DIM
    
    stats = jepa_predictor.get_stats()
    assert stats["total_latent_predictions"] > 0
    assert stats["latent_dimensions"] == 64

def test_jepa_followup_intent_generation():
    """Test JEPA followup prompt prediction."""
    followups = jepa_predictor.predict_followup_prompts("Deploy Python web app with Docker")
    assert isinstance(followups, list)
    assert len(followups) > 0
    assert any("docker" in f.lower() or "container" in f.lower() for f in followups)

@pytest.mark.asyncio
async def test_jepa_background_cache_prewarming():
    """Test background latent cache pre-warming."""
    tenant_id = "test_jepa_tenant"
    prompt = "What is the price of Bitcoin today?"
    
    await jepa_predictor.prewarm_latent_cache(tenant_id, prompt)
    
    stats = jepa_predictor.get_stats()
    assert stats["total_prewarm_cache_hits"] > 0
