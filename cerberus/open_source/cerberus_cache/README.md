# ⚡ cerberus-cache
> Zero-Ops SIMD Vector Cache & Smart Volatility TTL Engine for LLM Apps.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)

---

## ⚡ Key Features

- **`TurboVec` Vector Store**: Pure Python + NumPy SIMD vector similarity index executing cosine distance calculations in sub-millisecond time. No Qdrant, Pinecone, or Milvus server cluster required!
- **`TTLClassifier` (Smart Temporal Decay)**: Auto-assigns custom TTLs based on prompt volatility (e.g. 120s for stock quotes / BTC, 30 days for static knowledge queries like "Explain relativity").

---

## 💻 Quickstart

```python
from cerberus_cache import TurboVec, TTLClassifier

# 1. Initialize TurboVec
cache = TurboVec(dim=64, similarity_threshold=0.92)

# 2. Add Vector Entries
vec_a = [0.1] * 64
cache.add("query_123", vec_a, payload={"response": "Docker is a containerization platform."})

# 3. Fast Cosine Similarity Query
result, score, payload = cache.search([0.102] * 64)
print(score, payload["response"])
# Output: 0.9998 "Docker is a containerization platform."

# 4. Volatility-Based TTL Assignment
ttl_seconds, category = TTLClassifier.classify("What is the current BTC price?")
print(ttl_seconds, category)
# Output: 120 VOLATILE
```
