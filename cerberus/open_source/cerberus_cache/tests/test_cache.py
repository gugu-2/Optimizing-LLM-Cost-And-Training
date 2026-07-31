import pytest
import numpy as np
from cerberus_cache import TurboVec, TTLClassifier

def test_turbovec_search():
    cache = TurboVec(dim=8, similarity_threshold=0.90)
    vec1 = [1.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    cache.add("item1", vec1, {"answer": "hello world"})
    
    # Query with identical vector
    key, score, payload = cache.search(vec1)
    assert key == "item1"
    assert score >= 0.99
    assert payload["answer"] == "hello world"

def test_ttl_classifier():
    ttl, category = TTLClassifier.classify("What is the current BTC price?")
    assert ttl == 120
    assert category == "VOLATILE"
    
    ttl_static, category_static = TTLClassifier.classify("Explain general relativity")
    assert ttl_static == 2592000
    assert category_static == "STATIC"
