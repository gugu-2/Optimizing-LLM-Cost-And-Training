import re
from typing import Tuple

class TTLClassifier:
    """Classifies prompt volatility and assigns dynamic TTL in seconds."""

    VOLATILE_KEYWORDS = ["stock", "price", "btc", "eth", "weather", "news", "today", "latest", "now"]

    @classmethod
    def classify(cls, prompt: str) -> Tuple[int, str]:
        p_lower = prompt.lower()
        for kw in cls.VOLATILE_KEYWORDS:
            if re.search(rf"\b{kw}\b", p_lower):
                return 120, "VOLATILE"  # 2 minute TTL
        return 2592000, "STATIC"  # 30 day TTL
