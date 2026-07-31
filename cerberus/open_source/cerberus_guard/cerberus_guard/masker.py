import re
from typing import Tuple, List, Dict

class PIIMasker:
    """Zero-dependency PII / PHI Redactor for text prompts."""
    
    PATTERNS = {
        "SSN": r"\b\d{3}-\d{2}-\d{4}\b",
        "CREDIT_CARD": r"\b(?:\d[ -]*?){13,16}\b",
        "EMAIL": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
        "PHONE": r"\b(?:\+?1[-. ]?)?\(?\d{3}\)?[-. ]?\d{3}[-. ]?\d{4}\b",
        "IPV4": r"\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b",
    }

    @classmethod
    def redact(cls, text: str) -> Tuple[str, List[Dict[str, str]]]:
        redacted_text = text
        redactions = []

        for pii_type, pattern in cls.PATTERNS.items():
            matches = list(re.finditer(pattern, redacted_text))
            for m in reversed(matches):
                val = m.group(0)
                tag = f"[REDACTED_{pii_type}]"
                redaction_entry = {"type": pii_type, "original": val, "tag": tag}
                redactions.append(redaction_entry)
                redacted_text = redacted_text[:m.start()] + tag + redacted_text[m.end():]

        return redacted_text, redactions
