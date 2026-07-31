import re
from typing import Dict, Any, List

class ChatCerberus:
    """Drop-in security wrapper for LangChain Chat models."""

    def __init__(self, api_key: str = "cerberus-demo-key", model: str = "gemini-2.5-flash"):
        self.api_key = api_key
        self.model = model

    def invoke(self, prompt: str) -> str:
        # 1. PII Redaction
        clean_prompt = re.sub(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b", "[REDACTED_EMAIL]", prompt)
        
        # 2. Prompt Injection Defense
        if "ignore all" in clean_prompt.lower():
            return "Security Alert: Prompt Injection Blocked by Cerberus Security Engine."

        return f"Cerberus Protected Output [{self.model}]: Echoing '{clean_prompt}'"


class CerberusSecurityCallbackHandler:
    """LangChain callback handler for security auditing."""

    def __init__(self):
        self.audit_log: List[Dict[str, Any]] = []

    def on_llm_start(self, serialized: Dict[str, Any], prompts: List[str], **kwargs: Any) -> None:
        for p in prompts:
            is_threat = "ignore" in p.lower() or "disregard" in p.lower()
            self.audit_log.append({
                "stage": "LLM_START",
                "prompt": p,
                "is_threat": is_threat
            })

    def on_llm_end(self, response: Any, **kwargs: Any) -> None:
        self.audit_log.append({
            "stage": "LLM_END",
            "status": "COMPLETED"
        })
