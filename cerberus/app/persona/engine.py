"""
Semantic Persona Engine.
Dynamically injects persona traits into the system prompt based on user ID or role.
"""
import logging
from typing import Optional

logger = logging.getLogger("cerberus.persona")

class PersonaEngine:
    def __init__(self):
        # Maps user_id -> persona description
        # E.g., {"user_123": "Expert AI Researcher, prefers terse technical answers."}
        self._personas: dict[str, str] = {}
        
    def set_persona(self, user_id: str, persona_desc: str):
        self._personas[user_id] = persona_desc
        logger.info(f"[PERSONA] Set persona for user {user_id}")

    def inject_persona(self, system_prompt: Optional[str], user_id: Optional[str]) -> Optional[str]:
        """
        Appends the user's specific persona to the system prompt, if one exists.
        """
        if not user_id:
            return system_prompt
            
        persona = self._personas.get(user_id)
        if not persona:
            return system_prompt
            
        logger.info(f"[PERSONA] Injecting persona for {user_id}")
        
        base_prompt = system_prompt or ""
        injection = f"\n\n[USER PERSONA Context: Tailor your response for this user: {persona}]"
        
        return base_prompt + injection

persona_engine = PersonaEngine()
