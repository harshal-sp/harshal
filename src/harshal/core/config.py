import json
import os
from pathlib import Path
from platformdirs import user_config_dir

try:
    import tomllib
except ImportError:
    try:
        import toml as tomllib
    except ImportError:
        # Mini fallback parser for TOML if neither is available
        class tomllib:
            @staticmethod
            def loads(s):
                import re
                res = {}
                current = res
                for line in s.splitlines():
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if line.startswith("[") and line.endswith("]"):
                        section = line[1:-1].strip()
                        res[section] = {}
                        current = res[section]
                    elif "=" in line:
                        k, v = line.split("=", 1)
                        k = k.strip()
                        v = v.strip().strip('"').strip("'")
                        current[k] = v
                return res

CONFIG_DIR = Path(user_config_dir("harshal", appauthor=False))
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULT_CONFIG = {
    "user": {
        "name": "Developer",
        "theme": "cheerful & witty"
    },
    "ai": {
        "provider": "Google Gemini",
        "model": "",
        "api_key": "",
        "endpoint": ""
    },
    "notes": {
        "directory": ""
    },
    "ide": {
        "nvim_path": "",
        "config_dir": ""
    },
    "glow": {
        "path": "",
        "style": "auto",
        "width": 80
    },
    "wttr_default_city": "",
    "dpaste_expiry": "oneweek"
}

class ConfigManager:
    def __init__(self):
        self.config_path = CONFIG_FILE
        self.config_dir = CONFIG_DIR

    def exists(self) -> bool:
        return self.config_path.exists()

    def load(self) -> dict:
        if not self.config_path.exists():
            # Initialize with default config
            self.save(DEFAULT_CONFIG)
            return DEFAULT_CONFIG.copy()
        
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                # Deep merge defaults
                merged = DEFAULT_CONFIG.copy()
                for section in ["user", "ai", "notes", "ide", "glow"]:
                    if section in data and isinstance(data[section], dict):
                        merged[section].update(data[section])
                for k, v in data.items():
                    if k not in ["user", "ai", "notes", "ide", "glow"]:
                        merged[k] = v
                return merged
        except Exception:
            return DEFAULT_CONFIG.copy()

    def save(self, config_dict: dict) -> None:
        try:
            self.config_dir.mkdir(parents=True, exist_ok=True)
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(config_dict, f, indent=4)
        except Exception:
            pass

    def get(self, key: str, default=None):
        config = self.load()
        parts = key.split(".")
        val = config
        for part in parts:
            if isinstance(val, dict) and part in val:
                val = val[part]
            else:
                return default
        return val

    def set(self, key: str, value) -> None:
        config = self.load()
        parts = key.split(".")
        
        # Traverse and set
        val = config
        for part in parts[:-1]:
            if part not in val or not isinstance(val[part], dict):
                val[part] = {}
            val = val[part]
            
        val[parts[-1]] = value
        self.save(config)

    def run_setup_wizard(self):
        from prompt_toolkit.shortcuts import input_dialog, radiolist_dialog, message_dialog
        
        # 1. Welcome Dialog
        message_dialog(
            title="Harshal Setup",
            text="Welcome to the Harshal Interactive Setup Wizard!\nWe will configure your personality, theme, and AI connection settings."
        ).run()

        # 2. Get user name
        name = input_dialog(
            title="User Profile",
            text="What is your name?",
            default=self.get("user.name", "Developer")
        ).run()
        if name is None:
            return
        
        # 3. Choose theme
        theme = radiolist_dialog(
            title="Visual & Personality Theme",
            text="Choose your Harshal personality theme:",
            values=[
                ("cheerful & witty", "Cheerful & Witty"),
                ("serious/professional", "Serious & Professional"),
                ("retro-cyber", "Retro-Cyber (Cyberpunk)"),
                ("cute", "Cute & Cozy")
            ],
            default=self.get("user.theme", "cheerful & witty")
        ).run()
        if theme is None:
            return

        # 4. Choose AI Provider
        provider = radiolist_dialog(
            title="AI Connection Provider",
            text="Select your AI API provider:",
            values=[
                ("Google Gemini", "Google Gemini"),
                ("OpenAI", "OpenAI"),
                ("Anthropic", "Anthropic"),
                ("Groq", "Groq (Fast LPU)"),
                ("Ollama", "Ollama (Local Offline LLM)")
            ],
            default=self.get("ai.provider", "Google Gemini")
        ).run()
        if provider is None:
            return

        # 5. Get API Key
        api_key = input_dialog(
            title="API Security",
            text="Enter your API Key (Leave empty if not required):",
            password=True,
            default=self.get("ai.api_key", "")
        ).run()
        if api_key is None:
            return

        # 6. Get Model
        model = input_dialog(
            title="AI Model Selection",
            text="Enter AI Model name (Leave empty for default mapping):",
            default=self.get("ai.model", "")
        ).run()
        if model is None:
            return

        # 7. Get Endpoint
        endpoint = input_dialog(
            title="Custom Gateway Endpoint",
            text="Enter custom Endpoint URL (Optional, leave empty for standard):",
            default=self.get("ai.endpoint", "")
        ).run()
        if endpoint is None:
            return

        # Save all config values
        self.set("user.name", name)
        self.set("user.theme", theme)
        self.set("ai.provider", provider)
        self.set("ai.api_key", api_key)
        self.set("ai.model", model)
        self.set("ai.endpoint", endpoint)

        message_dialog(
            title="Setup Complete",
            text="Harshal configuration updated successfully!\nYou can now start using the companion."
        ).run()

# Legacy module-level helper functions for backwards compatibility
def load_config() -> dict:
    return ConfigManager().load()

def save_config(config: dict) -> None:
    ConfigManager().save(config)

def get_config_value(key: str, default=None):
    return ConfigManager().get(key, default)

def set_config_value(key: str, value) -> None:
    ConfigManager().set(key, value)
