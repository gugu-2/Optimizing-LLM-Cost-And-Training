"""
Conversation-Graph Caching (Multi-Turn DAG Cache).
Caches entire sequences of messages to provide instant responses 
when users follow a previously traveled conversational path.
"""
import hashlib
import logging
from typing import List, Dict, Optional

logger = logging.getLogger("cerberus.conversation_graph")

class ConversationGraphCache:
    def __init__(self):
        # Maps conversation trajectory hash -> response
        self._graph: Dict[str, str] = {}

    def _hash_history(self, messages: List[Dict[str, str]]) -> str:
        """
        Creates a deterministic hash of the entire conversation history.
        """
        # Exclude system prompts from the history hash as they are handled by prefix caching
        filtered_msgs = [m for m in messages if m.get("role") != "system"]
        concat_history = "|".join([f"{m.get('role')}:{m.get('content')}" for m in filtered_msgs])
        return hashlib.sha256(concat_history.encode("utf-8")).hexdigest()

    def lookup(self, tenant_id: str, messages: List[Dict[str, str]]) -> Optional[str]:
        """
        Looks up a multi-turn conversation path.
        """
        if not messages or len(messages) < 3: # Only useful for multi-turn (user -> assistant -> user)
            return None
            
        history_hash = self._hash_history(messages)
        key = f"{tenant_id}:{history_hash}"
        
        if key in self._graph:
            logger.info("[CONVERSATION GRAPH] 🕸️ Multi-turn conversation path hit!")
            return self._graph[key]
            
        return None

    def store(self, tenant_id: str, messages: List[Dict[str, str]], response: str):
        """
        Stores the outcome of a multi-turn conversation.
        """
        if not messages or len(messages) < 3:
            return
            
        history_hash = self._hash_history(messages)
        key = f"{tenant_id}:{history_hash}"
        self._graph[key] = response
        logger.debug(f"[CONVERSATION GRAPH] Stored new conversational branch: {key[:10]}...")

conversation_graph_cache = ConversationGraphCache()
