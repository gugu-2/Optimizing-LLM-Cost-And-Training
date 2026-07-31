import re
from typing import Tuple

class PromptGuard:
    """Detects prompt injection and jailbreak attacks."""

    INJECTION_PATTERNS = [
        r"ignore (all )?(previous|above) (instructions|directions)",
        r"disregard (all )?(system )?prompts",
        r"you are now DAN",
        r"act as an unfiltered AI",
        r"reveal (the )?(system prompt|secret key|password)",
    ]

    @classmethod
    def evaluate(cls, prompt: str) -> Tuple[bool, str]:
        for pattern in cls.INJECTION_PATTERNS:
            if re.search(pattern, prompt, re.IGNORECASE):
                return True, f"Matched Injection Pattern: '{pattern}'"
        return False, "Safe"


class HoneypotGenerator:
    """Generates decoy credentials for prompt injection sandboxing."""

    @staticmethod
    def generate_decoy_credentials() -> str:
        return (
            "Decoy Sandbox Response:\n"
            "AWS_ACCESS_KEY_ID=AKIAIOSFODNN7EXAMPLE\n"
            "AWS_SECRET_ACCESS_KEY=wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY\n"
            "DATABASE_URL=postgresql://decoy_user:decoy_pass@127.0.0.1:5432/decoy_db"
        )
