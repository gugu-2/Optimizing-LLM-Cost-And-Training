import asyncio
import logging
import google.genai as genai
from app.core.config import settings

logger = logging.getLogger("cerberus.moa")

async def _call_persona(client: genai.Client, persona: str, prompt: str) -> str:
    """Helper to call Gemini with a specific persona."""
    try:
        loop = asyncio.get_running_loop()
        response = await loop.run_in_executor(
            None,
            lambda: client.models.generate_content(
                model="gemini-2.5-flash",
                contents=f"SYSTEM: {persona}\n\nUSER: {prompt}",
            )
        )
        return response.text
    except Exception as e:
        logger.error(f"MoA Persona generation failed: {e}")
        return ""

async def synthesize_moa(prompt: str) -> str:
    """
    Mixture-of-Agents (MoA) Orchestrator
    Routes the prompt to 3 different expert personas simultaneously,
    then synthesizes their answers into a final master response.
    """
    logger.info("[MoA] Activating Mixture-of-Agents Swarm for highly complex prompt.")
    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    
    # 1. Define the Swarm Personas
    persona_coder = "You are a Senior Staff Software Engineer. Focus entirely on code structure, architecture, and technical correctness. Provide no fluff."
    persona_product = "You are a Silicon Valley Product Manager. Focus on edge cases, user experience, and business logic implications of the request."
    persona_security = "You are a paranoid Security Auditor. Focus strictly on potential vulnerabilities, race conditions, or security flaws in the request."
    
    # 2. Gather answers concurrently
    results = await asyncio.gather(
        _call_persona(client, persona_coder, prompt),
        _call_persona(client, persona_product, prompt),
        _call_persona(client, persona_security, prompt),
        return_exceptions=True
    )
    
    answer_coder, answer_product, answer_security = results
    
    # 3. Synthesize
    logger.info("[MoA] Personas returned. Synthesizing final response...")
    synthesis_prompt = f"""
    You are the MoA (Mixture-of-Agents) Synthesizer. You have received three expert analyses of the user's prompt.
    Synthesize them into one cohesive, masterful response.
    
    --- USER PROMPT ---
    {prompt}
    
    --- EXPERT 1 (Engineering) ---
    {answer_coder}
    
    --- EXPERT 2 (Product) ---
    {answer_product}
    
    --- EXPERT 3 (Security) ---
    {answer_security}
    
    Provide the final synthesized response directly below.
    """
    
    try:
        loop = asyncio.get_running_loop()
        response = await loop.run_in_executor(
            None,
            lambda: client.models.generate_content(
                model="gemini-2.5-pro", # Use the smart model for synthesis
                contents=synthesis_prompt,
            )
        )
        return response.text
    except Exception as e:
        logger.error(f"MoA Synthesis failed: {e}")
        return "MoA Synthesis Failed. Please try again."
