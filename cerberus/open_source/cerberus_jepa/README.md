# 🔮 cerberus-jepa
> Non-Generative Latent Intent Predictor based on Yann LeCun's Joint Embedding Predictive Architecture (JEPA).

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)

---

## ⚡ Key Features

- **Non-Generative Trajectory Prediction**: Evaluates $s_y = g_\phi(s_x, z)$ in sub-5ms, completely bypassing generative token-decoder overhead.
- **Latent Embedding Projection**: Projects context text into a normalized 64-dimensional latent representation space.
- **Predictive Intent Pre-Fetching**: Generates probable follow-up queries to pre-warm semantic caches before the user finishes typing.

---

## 💻 Quickstart

```python
from cerberus_jepa import JEPAPredictor

predictor = JEPAPredictor()

# 1. Encode Context into Latent Representation (s_x)
sx = predictor.encode_latent("Deploy Python web app with Docker")
print(f"Latent Dimensions: {len(sx)}")

# 2. Predict Target Vector (s_y = g_phi(s_x, z))
sy = predictor.predict_latent_target(sx)

# 3. Predict Follow-up Query Intent Trajectories
followups = predictor.predict_followup_prompts("Deploy Python web app with Docker")
print(followups)
# Output:
# [
#   "How do I write a production Dockerfile for this application?",
#   "How do I run this container with docker-compose?"
# ]
```
