"""
Smart TTL Classifier
Assigns a TTL based on semantic volatility of the prompt.
"""
import re

VOLATILE_PATTERNS = [
    r"\b(price|rate|cost|now|today|current|live|realtime|latest)\b",
    r"\b(bitcoin|crypto|stock|weather|news|trending)\b",
]

STATIC_PATTERNS = [
    r"\b(explain|what is|how does|define|concept|theory|history)\b",
    r"\b(recursion|algorithm|sorting|python|javascript|sql)\b",
]

TTL_MAP = {
    "REALTIME": 0,       # Never cache
    "VOLATILE": 120,     # 2 minutes
    "DYNAMIC": 21600,    # 6 hours
    "SEMI_STATIC": 86400,# 24 hours
    "STATIC": 2592000,   # 30 days
}

class TTLClassifier:
    def classify(self, prompt: str) -> tuple[str, int]:
        p = prompt.lower()
        for pattern in VOLATILE_PATTERNS:
            if re.search(pattern, p):
                return "VOLATILE", TTL_MAP["VOLATILE"]
        for pattern in STATIC_PATTERNS:
            if re.search(pattern, p):
                return "STATIC", TTL_MAP["STATIC"]
        return "SEMI_STATIC", TTL_MAP["SEMI_STATIC"]

ttl_classifier = TTLClassifier()
