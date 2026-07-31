import numpy as np
import hashlib
from typing import List

class JEPAPredictor:
    """Joint Embedding Predictive Architecture (JEPA) Latent Intent Predictor."""

    def __init__(self, latent_dim: int = 64):
        self.latent_dim = latent_dim
        np.random.seed(42)
        # Latent projection weight matrix (g_phi)
        self.W_proj = np.random.randn(latent_dim, latent_dim).astype(np.float32) * 0.05
        np.fill_diagonal(self.W_proj, 0.9)  # Smooth transition prior

    def encode_latent(self, prompt: str) -> List[float]:
        """Encodes text into a normalized 64-dim representation vector (s_x)."""
        vec = np.zeros(self.latent_dim, dtype=np.float32)
        tokens = prompt.lower().split()
        for tok in tokens:
            h = int(hashlib.md5(tok.encode()).hexdigest(), 16)
            idx = h % self.latent_dim
            vec[idx] += 1.0

        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        return vec.tolist()

    def predict_latent_target(self, context_vec: List[float]) -> List[float]:
        """Predicts latent target vector s_y = g_phi(s_x, z) in sub-5ms."""
        s_x = np.array(context_vec, dtype=np.float32)
        s_y = np.dot(self.W_proj, s_x)
        norm = np.linalg.norm(s_y)
        if norm > 0:
            s_y = s_y / norm
        return s_y.tolist()

    def predict_followup_prompts(self, prompt: str) -> List[str]:
        """Generates probable intent follow-up query templates."""
        p_lower = prompt.lower()
        if "docker" in p_lower:
            return [
                "How do I write a production Dockerfile for this application?",
                "How do I run this container with docker-compose?",
            ]
        elif "api" in p_lower or "fastapi" in p_lower:
            return [
                "How do I set up JWT authentication for these API endpoints?",
                "How do I write unit tests with pytest for FastAPI?",
            ]
        else:
            return [
                f"How do I write unit tests for: {prompt}?",
                f"What are best practices and performance optimizations for: {prompt}?",
            ]
