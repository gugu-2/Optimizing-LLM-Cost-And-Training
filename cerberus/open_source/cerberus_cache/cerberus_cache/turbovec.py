import numpy as np
from typing import Tuple, Optional, Dict, Any

class TurboVec:
    """SIMD-accelerated in-memory vector store using NumPy."""

    def __init__(self, dim: int = 64, similarity_threshold: float = 0.90):
        self.dim = dim
        self.similarity_threshold = similarity_threshold
        self.ids = []
        self.vectors = np.empty((0, dim), dtype=np.float32)
        self.payloads = []

    def add(self, key_id: str, vector: list | np.ndarray, payload: Dict[str, Any]):
        vec = np.array(vector, dtype=np.float32)
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec = vec / norm
        
        self.ids.append(key_id)
        self.vectors = np.vstack([self.vectors, vec]) if self.vectors.size > 0 else np.array([vec])
        self.payloads.append(payload)

    def search(self, query_vector: list | np.ndarray) -> Tuple[Optional[str], float, Optional[Dict[str, Any]]]:
        if len(self.ids) == 0:
            return None, 0.0, None

        q_vec = np.array(query_vector, dtype=np.float32)
        norm = np.linalg.norm(q_vec)
        if norm > 0:
            q_vec = q_vec / norm

        # SIMD dot product across all stored vectors
        scores = np.dot(self.vectors, q_vec)
        best_idx = int(np.argmax(scores))
        best_score = float(scores[best_idx])

        if best_score >= self.similarity_threshold:
            return self.ids[best_idx], best_score, self.payloads[best_idx]
        
        return None, best_score, None
