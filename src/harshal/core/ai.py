import random
from harshal.core.ai_engine import AIEngine

MOCK_PERSONALITY_RESPONSES = {
    "cheerful & witty": [
        "Looks like you're offline or your API key is missing. Go configure it, coding champ!",
        "Compile errors are just code's way of saying it wants attention. Let's fix that key first!",
    ],
    "serious/professional": [
        "AI engine offline. Verify configuration and network settings.",
    ],
    "retro-cyber": [
        "Matrix link severed. Config key not found in main terminal.",
    ],
    "cute": [
        "Oh noes! The AI puppy went to sleep. Let's configure it so we can play! (◕‿◕✿)",
    ]
}

def query_ai(prompt: str, system_prompt_override: str = None) -> str:
    """
    Query the AI engine using the shared AIEngine.
    Falls back gracefully if litellm is missing, network fails, or keys are not set.
    """
    try:
        engine = AIEngine()
        # Query the stream and assemble the content
        tokens = list(engine.get_completion_stream(
            messages=[{"role": "user", "content": prompt}],
            system_prompt_override=system_prompt_override
        ))
        
        full_response = "".join(tokens).strip()
        
        # Check for litellm missing or AI errors
        if "[AI Error:" in full_response or "Please install it" in full_response:
            # Fall back to localized personality mock comment
            from harshal.core.config import ConfigManager
            theme = ConfigManager().get("user.theme", "cheerful & witty").lower()
            mocks = MOCK_PERSONALITY_RESPONSES.get(theme, MOCK_PERSONALITY_RESPONSES["cheerful & witty"])
            return random.choice(mocks)
            
        return full_response
    except Exception:
        # Generic offline mock
        return "I'm offline right now, but I believe in your code!"
