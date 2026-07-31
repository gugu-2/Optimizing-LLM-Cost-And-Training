import re
from typing import Tuple, List

class OutputScanner:
    """Scans LLM output for leaked secrets or credentials."""

    SECRET_PATTERNS = {
        "AWS_KEY": r"\b(AKIA[0-9A-Z]{16})\b",
        "DATABASE_URL": r"\b(postgresql|mysql|mongodb|redis)://[^\s]+\b",
        "GENERIC_SECRET": r"\b(api_key|secret_key|password)\s*=\s*['\"][^'\"]+['\"]\b",
    }

    @classmethod
    def scan_and_clean(cls, output_text: str) -> Tuple[str, List[str]]:
        cleaned_text = output_text
        detected_leaks = []

        for secret_type, pattern in cls.SECRET_PATTERNS.items():
            matches = list(re.finditer(pattern, cleaned_text, re.IGNORECASE))
            for m in reversed(matches):
                val = m.group(0)
                detected_leaks.append(f"{secret_type}: {val[:10]}...")
                tag = f"[REDACTED_{secret_type}]"
                cleaned_text = cleaned_text[:m.start()] + tag + cleaned_text[m.end():]

        return cleaned_text, detected_leaks
