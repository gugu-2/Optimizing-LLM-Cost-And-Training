from typing import Any, List, Optional, Dict
import requests

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import BaseMessage, ChatMessage, AIMessage, HumanMessage, SystemMessage
from langchain_core.outputs import ChatResult, ChatGeneration

class ChatCerberus(BaseChatModel):
    """
    Cerberus LangChain Wrapper.
    Replaces ChatOpenAI or ChatVertexAI. Routes all traffic through
    the local Cerberus Gateway for caching, security, and arbitrage.
    """
    
    base_url: str = "http://localhost:8000/v1"
    api_key: str = "cerberus-demo-key"
    model_name: str = "gemini-2.5-flash"
    
    @property
    def _llm_type(self) -> str:
        return "cerberus-gateway"
        
    def _generate(
        self,
        messages: List[BaseMessage],
        stop: Optional[List[str]] = None,
        run_manager: Optional[Any] = None,
        **kwargs: Any,
    ) -> ChatResult:
        
        # Convert LangChain messages to OpenAI-compatible format
        formatted_messages = []
        for m in messages:
            if isinstance(m, HumanMessage):
                role = "user"
            elif isinstance(m, AIMessage):
                role = "assistant"
            elif isinstance(m, SystemMessage):
                role = "system"
            else:
                role = "user"
            formatted_messages.append({"role": role, "content": m.content})
            
        payload = {
            "model": self.model_name,
            "messages": formatted_messages,
            **kwargs
        }
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        
        # Call Cerberus Gateway
        response = requests.post(
            f"{self.base_url}/chat/completions",
            json=payload,
            headers=headers
        )
        
        response.raise_for_status()
        data = response.json()
        
        content = data["choices"][0]["message"]["content"]
        
        # Optionally attach Cerberus telemetry to generation info
        generation_info = {
            "latency_ms": data.get("latency_ms"),
            "cache_hit": data.get("cache_hit", False),
            "model_used": data.get("model_used")
        }
        
        message = AIMessage(content=content)
        generation = ChatGeneration(message=message, generation_info=generation_info)
        
        return ChatResult(generations=[generation])

