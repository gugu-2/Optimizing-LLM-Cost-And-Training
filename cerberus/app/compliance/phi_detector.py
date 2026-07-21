"""
PHI Detector (HIPAA Compliance).
Uses local Regex & NLP (mocked here) to detect and mask PII/PHI before it leaves our network.
"""
import re
import logging
import uuid
from typing import Tuple

logger = logging.getLogger("cerberus.compliance")

class PHIDetector:
    def __init__(self):
        # A simple regex for SSNs, phone numbers, and emails as a placeholder
        self.ssn_pattern = re.compile(r"\b\d{3}-\d{2}-\d{4}\b")
        self.phone_pattern = re.compile(r"\b\d{3}-\d{3}-\d{4}\b")
        self.email_pattern = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")

    def mask(self, text: str) -> Tuple[str, dict]:
        """
        Replaces sensitive info with a vault token.
        Returns (masked_text, vault_map)
        """
        vault_map = {}
        
        def replace_match(match, prefix="TOKEN"):
            val = match.group(0)
            token = f"[{prefix}_{uuid.uuid4().hex[:8].upper()}]"
            vault_map[token] = val
            return token

        # Masking
        masked = self.ssn_pattern.sub(lambda m: replace_match(m, "SSN"), text)
        masked = self.phone_pattern.sub(lambda m: replace_match(m, "PHONE"), masked)
        masked = self.email_pattern.sub(lambda m: replace_match(m, "EMAIL"), masked)
        
        if vault_map:
            logger.info(f"[COMPLIANCE] Masked {len(vault_map)} sensitive entities.")
            
        return masked, vault_map

    def unmask(self, text: str, vault_map: dict) -> str:
        """Restores vaulted tokens in the final LLM response back to plaintext."""
        unmasked = text
        for token, val in vault_map.items():
            unmasked = unmasked.replace(token, val)
        return unmasked

phi_detector = PHIDetector()
