import re
import logging

logger = logging.getLogger("cerberus.security.pii")

class PIIMasker:
    """
    Regex-based Data Loss Prevention (DLP) for PII Masking.
    Scans user prompts and redacts sensitive information before
    it reaches the LLM.
    """
    
    # Common PII Regex Patterns
    PATTERNS = {
        "EMAIL": r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,7}\b',
        "SSN": r'\b\d{3}-\d{2}-\d{4}\b',
        "CREDIT_CARD": r'\b(?:\d[ -]*?){13,16}\b', # Simple 13-16 digit CC matcher
        "PHONE_NUMBER": r'\b(?:\+?1[-.\s]?)?\(?([0-9]{3})\)?[-.\s]?([0-9]{3})[-.\s]?([0-9]{4})\b'
    }

    @classmethod
    def mask(cls, text: str) -> str:
        if not text:
            return text
            
        masked_text = text
        found_pii = False
        
        for pii_type, pattern in cls.PATTERNS.items():
            def repl(match):
                nonlocal found_pii
                found_pii = True
                return f"[REDACTED_{pii_type}]"
                
            # Ignore false positives like short numbers for CCs, this is a simplified regex.
            # In a real app we might use Microsoft Presidio or spaCy NER.
            masked_text = re.sub(pattern, repl, masked_text)
            
        if found_pii:
            logger.warning("[PII] Redacted sensitive information from prompt.")
            
        return masked_text
        
pii_masker = PIIMasker()
