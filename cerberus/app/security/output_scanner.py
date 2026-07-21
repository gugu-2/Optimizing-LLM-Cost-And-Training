import re
import logging

logger = logging.getLogger("cerberus.security.output")

class OutputScanner:
    """
    Scans LLM outputs to prevent accidental leakage of sensitive
    internal secrets, API keys, or private infrastructure details.
    """
    
    # Common Secret Patterns
    SECRET_PATTERNS = {
        "AWS_ACCESS_KEY": r'(?i)AKIA[0-9A-Z]{16}',
        "AWS_SECRET_KEY": r'(?i)(?:aws_secret_access_key|aws_secret_key).*=.*([A-Za-z0-9/+=]{40})',
        "GOOGLE_API_KEY": r'AIza[0-9A-Za-z-_]{35}',
        "GENERIC_PASSWORD": r'(?i)(?:password|passwd|pwd|pass)\s*[=:]\s*[^\s]+',
        "PRIVATE_KEY": r'-----BEGIN (?:RSA |OPENSSH )?PRIVATE KEY-----'
    }

    @classmethod
    def scan(cls, text: str) -> bool:
        """
        Returns True if a secret was detected (leakage), False otherwise.
        """
        if not text:
            return False
            
        for secret_type, pattern in cls.SECRET_PATTERNS.items():
            if re.search(pattern, text):
                logger.error(f"[LEAK PREVENTED] Blocked output containing potential {secret_type}.")
                return True
                
        return False
        
output_scanner = OutputScanner()
