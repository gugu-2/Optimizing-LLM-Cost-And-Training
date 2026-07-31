import pytest
from cerberus_jepa import JEPAPredictor

def test_jepa_latent_encoding():
    predictor = JEPAPredictor(latent_dim=64)
    sx = predictor.encode_latent("Deploy FastAPI web application")
    assert len(sx) == 64
    
def test_jepa_target_projection():
    predictor = JEPAPredictor(latent_dim=64)
    sx = predictor.encode_latent("Deploy FastAPI web application")
    sy = predictor.predict_latent_target(sx)
    assert len(sy) == 64
    
def test_jepa_followups():
    predictor = JEPAPredictor()
    followups = predictor.predict_followup_prompts("Deploy Python web app with Docker")
    assert len(followups) >= 2
    assert "Dockerfile" in followups[0]
