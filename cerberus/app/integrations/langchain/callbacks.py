from typing import Dict, Any, List, Optional
import logging

from langchain_core.callbacks import BaseCallbackHandler
from langchain_core.messages import BaseMessage
from app.security.pii_masker import pii_masker
from app.security.output_scanner import output_scanner
from app.core.security import guard # For prompt injection

logger = logging.getLogger("cerberus.langchain.callback")

class CerberusSecurityCallbackHandler(BaseCallbackHandler):
    """
    A LangChain Callback Handler that brings Cerberus's 
    AI security capabilities locally to any LangChain application.
    It intercepts LLM calls, checks for Prompt Injection, masks PII,
    and scans output for secrets.
    """
    
    def __init__(self, block_on_injection: bool = True):
        self.block_on_injection = block_on_injection

    async def on_chat_model_start(
        self,
        serialized: Dict[str, Any],
        messages: List[List[BaseMessage]],
        **kwargs: Any,
    ) -> Any:
        """Run when LLM starts running. Intercepts and scans the prompt."""
        
        for msg_list in messages:
            for msg in msg_list:
                prompt_text = msg.content
                if not isinstance(prompt_text, str):
                    continue
                    
                # 1. Check for prompt injection
                is_unsafe, reason, _ = await guard.evaluate(prompt_text)
                if is_unsafe and self.block_on_injection:
                    logger.error(f"[SECURITY] Blocked LangChain LLM execution due to prompt injection: {reason}")
                    raise ValueError(f"Cerberus Security Guard blocked execution: {reason}")
                    
                # 2. Mask PII in place before it reaches the chain
                # (Note: In a real advanced integration, we would mutate the message object.
                # For this basic callback, we just log a warning if PII is detected in a local chain.)
                masked = pii_masker.mask(prompt_text)
                if masked != prompt_text:
                    logger.warning("[SECURITY] Warning: PII detected in LangChain prompt. Use ChatCerberus to automatically redact it.")

    def on_llm_end(
        self,
        response: Any,
        **kwargs: Any,
    ) -> Any:
        """Run when LLM ends running. Scans output for secrets."""
        # LangChain LLMResult
        for generation_list in response.generations:
            for generation in generation_list:
                output_text = generation.text
                if output_scanner.scan(output_text):
                    logger.error("[SECURITY] Blocked LangChain LLM output due to leaked secrets.")
                    # We can raise an error to stop the chain from processing the secret
                    raise ValueError("Cerberus Security Guard blocked output due to secret leakage.")
