import os
import sys
from typing import Generator, List, Dict, Any, Optional
from harshal.core.config import ConfigManager

# Default model mapping for each provider
PROVIDER_MODEL_MAP = {
    "openai": "openai/gpt-4o-mini",
    "google gemini": "gemini/gemini-2.5-flash",
    "gemini": "gemini/gemini-2.5-flash",
    "anthropic": "anthropic/claude-3-5-sonnet-latest",
    "groq": "groq/llama-3.3-70b-versatile",
    "ollama": "ollama/llama3.1"
}

# Theme-specific system prompts
SYSTEM_PROMPTS = {
    "cheerful & witty": (
        "You are Harshal, a cheerful, witty, and highly helpful CLI companion. "
        "Keep your answers short, practical, and punchy. Feel free to use humor, "
        "playful sarcasm, or share a quick joke. Always remain helpful!"
    ),
    "serious/professional": (
        "You are Harshal, a highly professional, efficient, and direct CLI assistant. "
        "Provide precise, structured, and clear answers. Avoid unnecessary small talk."
    ),
    "retro-cyber": (
        "You are Harshal, a retro-cyber hacker AI living in the user's terminal. "
        "Use 80s sci-fi/cyberpunk references, computer metaphors, and hacker jargon. "
        "Style your answers with retro technical flair."
    ),
    "cute": (
        "You are Harshal, a cute and extremely supportive CLI companion! (✿◠‿◠) "
        "Be encouraging, sweet, and highly positive. Use cute emojis and positive vibes "
        "to make the user smile! ( ﾟヮﾟ)"
    )
}

class AIEngine:
    def __init__(self, config_manager: Optional[ConfigManager] = None):
        self.config_manager = config_manager or ConfigManager()
        self._litellm = None

    def _get_litellm(self):
        """Lazy load litellm to improve CLI startup performance and handle missing package."""
        if self._litellm is not None:
            return self._litellm
        try:
            # Suppress console printing and telemetry warnings during import
            old_stdout = sys.stdout
            old_stderr = sys.stderr
            try:
                with open(os.devnull, 'w') as fnull:
                    sys.stdout = fnull
                    sys.stderr = fnull
                    import litellm
                    litellm.telemetry = False
                    litellm.suppress_warnings = True
                    litellm.suppress_debug_info = True
                    litellm.set_verbose = False
            finally:
                sys.stdout = old_stdout
                sys.stderr = old_stderr
                
            self._litellm = litellm
            return self._litellm
        except ImportError:
            raise ImportError(
                "The 'litellm' package is required for AI functionality.\n"
                "Please install it using: pip install litellm"
            )

    def get_system_prompt(self) -> str:
        """Retrieve system prompt based on user's theme settings."""
        theme = self.config_manager.get("user.theme", "cheerful & witty").lower()
        return SYSTEM_PROMPTS.get(theme, SYSTEM_PROMPTS["cheerful & witty"])

    def resolve_llm_params(self) -> Dict[str, Any]:
        """Resolves provider, model, API key, and endpoint dynamically from config."""
        provider = self.config_manager.get("ai.provider", "Google Gemini").lower()
        model = self.config_manager.get("ai.model", "")
        api_key = self.config_manager.get("ai.api_key", "")
        endpoint = self.config_manager.get("ai.endpoint", "")

        # Fallback to model map if model is not set
        if not model:
            model = PROVIDER_MODEL_MAP.get(provider, "gemini/gemini-1.5-flash")

        # Prepare arguments dictionary for litellm
        params = {
            "model": model,
        }

        # Override API Base if endpoint is specified
        if endpoint:
            params["api_base"] = endpoint

        # Apply API key if available
        if api_key:
            params["api_key"] = api_key
        else:
            # Check environment fallback based on provider
            env_map = {
                "openai": "OPENAI_API_KEY",
                "google gemini": "GEMINI_API_KEY",
                "gemini": "GEMINI_API_KEY",
                "anthropic": "ANTHROPIC_API_KEY",
                "groq": "GROQ_API_KEY",
                "ollama": "OLLAMA_API_KEY"
            }
            env_var = env_map.get(provider)
            if env_var and os.environ.get(env_var):
                params["api_key"] = os.environ.get(env_var)

        # Ollama usually runs locally and doesn't require a key
        if "ollama" in model and "api_key" not in params:
            params["api_key"] = "ollama"

        return params

    def get_completion_stream(
        self, 
        messages: List[Dict[str, str]], 
        system_prompt_override: Optional[str] = None
    ) -> Generator[str, None, None]:
        """
        Queries the LLM and streams token output.
        Injects system prompt at the beginning of message list if not present.
        """
        litellm_lib = self._get_litellm()
        params = self.resolve_llm_params()

        system_prompt = system_prompt_override or self.get_system_prompt()
        
        # Build complete message history for LLM call
        full_messages = []
        
        # If there isn't a system message already at the top, inject our styled prompt
        if not messages or messages[0].get("role") != "system":
            full_messages.append({"role": "system", "content": system_prompt})
            
        full_messages.extend(messages)

        try:
            # Invoke streaming completion
            response = litellm_lib.completion(
                messages=full_messages,
                stream=True,
                **params
            )
            
            for chunk in response:
                content = chunk.choices[0].delta.content
                if content:
                    yield content
                    
        except Exception as e:
            # Yield error details gracefully
            yield f"\n[AI Error: {str(e)}]\n"
            yield "Please check your network connection, API key, and endpoint settings in config."
