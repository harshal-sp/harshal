from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical
from textual.widgets import Label, Input, Select, Button, Static

from harshal.core.config import ConfigManager
from harshal.core.ai_engine import PROVIDER_MODEL_MAP

RECOMMENDED_MODELS = {
    "Google Gemini": [
        ("Gemini 2.5 Flash (Recommended)", "gemini/gemini-2.5-flash"),
        ("Gemini 2.5 Pro", "gemini/gemini-2.5-pro"),
        ("Gemini 2.0 Flash", "gemini/gemini-2.0-flash"),
        ("Gemini 1.5 Flash", "gemini/gemini-1.5-flash"),
        ("Custom Model...", "custom")
    ],
    "OpenAI": [
        ("GPT-4o Mini (Recommended)", "openai/gpt-4o-mini"),
        ("GPT-4o", "openai/gpt-4o"),
        ("o1-mini", "openai/o1-mini"),
        ("o3-mini", "openai/o3-mini"),
        ("Custom Model...", "custom")
    ],
    "Anthropic": [
        ("Claude 3.5 Sonnet (Recommended)", "anthropic/claude-3-5-sonnet-latest"),
        ("Claude 3.5 Haiku", "anthropic/claude-3-5-haiku-latest"),
        ("Claude 3 Opus", "anthropic/claude-3-opus-latest"),
        ("Custom Model...", "custom")
    ],
    "Groq": [
        ("Llama 3.3 70B (Recommended)", "groq/llama-3.3-70b-versatile"),
        ("Llama 3.1 8B Instant", "groq/llama-3.1-8b-instant"),
        ("Custom Model...", "custom")
    ],
    "Ollama": [
        ("Llama 3.1 8B (Recommended)", "ollama/llama3.1"),
        ("Llama 3.2 3B", "ollama/llama3.2"),
        ("Custom Model...", "custom")
    ]
}

class SettingsScreen(Container):
    """Visual configuration dashboard for managing Harshal settings."""

    def compose(self) -> ComposeResult:
        yield Label("⚙️ SYSTEM CONFIGURATION & AI SELECTION", id="settings-title")
        
        with Horizontal(id="settings-grid"):
            # Left panel: User Profile & Preferences
            with Vertical(id="settings-profile-pane", classes="settings-panel"):
                yield Label("👤 User Profile", classes="section-header")
                
                yield Label("User Name:")
                yield Input(placeholder="Your name", id="settings-name")
                
                yield Label("Personality Theme:")
                yield Select(
                    options=[
                        ("Cheerful & Witty", "cheerful & witty"),
                        ("Serious & Professional", "serious/professional"),
                        ("Retro-Cyber", "retro-cyber"),
                        ("Cute & Cozy", "cute")
                    ],
                    id="settings-theme"
                )
                
                yield Label("Default City (Weather):")
                yield Input(placeholder="e.g. San Francisco", id="settings-city")
                
            # Right panel: AI Connection Setup
            with Vertical(id="settings-ai-pane", classes="settings-panel"):
                yield Label("🤖 AI Engine Provider & Models", classes="section-header")
                
                yield Label("Active Provider:")
                yield Select(
                    options=[
                        ("Google Gemini", "Google Gemini"),
                        ("OpenAI", "OpenAI"),
                        ("Anthropic", "Anthropic"),
                        ("Groq", "Groq"),
                        ("Ollama", "Ollama")
                    ],
                    id="settings-provider"
                )
                
                yield Label("Select Model:")
                yield Select(options=[("Choose Provider First", "none")], id="settings-model-select")
                
                # Hidden by default unless "custom" is selected in settings-model-select
                yield Label("Custom Model Identifier:", id="settings-custom-model-label")
                yield Input(placeholder="e.g. custom-provider/model-name", id="settings-custom-model-input")
                
                yield Label("API Security Key:")
                yield Input(placeholder="Your API Key (Leave empty to use env variables)", password=True, id="settings-api-key")
                
                yield Label("Custom API Gateway Endpoint (Optional):")
                yield Input(placeholder="e.g. http://localhost:11434", id="settings-endpoint")
                
        # Action Buttons
        with Horizontal(id="settings-actions"):
            yield Button("Apply Settings", id="settings-save-btn", variant="primary")
            yield Button("Reset defaults", id="settings-reset-btn", variant="error")
            yield Static(id="settings-feedback-label")
            
        yield Label("⌨️ Press [Tab] to navigate fields  •  [Enter] / [Ctrl+K] to save configuration", classes="shortcut-tip")

    def on_mount(self) -> None:
        self.config_manager = ConfigManager()
        self.load_settings()

    def load_settings(self) -> None:
        """Loads configuration and updates UI widgets."""
        name = self.config_manager.get("user.name", "Developer")
        theme = self.config_manager.get("user.theme", "cheerful & witty")
        city = self.config_manager.get("weather.city", "Unknown City")
        provider = self.config_manager.get("ai.provider", "Google Gemini")
        model = self.config_manager.get("ai.model", "")
        api_key = self.config_manager.get("ai.api_key", "")
        endpoint = self.config_manager.get("ai.endpoint", "")

        # Safe mapping for theme
        theme_map = {
            "cyber": "retro-cyber",
            "retro-cyber": "retro-cyber",
            "cyberpunk / hacker": "retro-cyber",
            "fun": "cheerful & witty",
            "cheerful & witty": "cheerful & witty",
            "serious": "serious/professional",
            "serious/professional": "serious/professional",
            "cute": "cute",
            "cute & cozy": "cute"
        }
        theme = theme_map.get(theme.lower(), "cheerful & witty")

        # Safe mapping for provider
        provider_map = {
            "google gemini": "Google Gemini",
            "gemini": "Google Gemini",
            "openai": "OpenAI",
            "anthropic": "Anthropic",
            "groq": "Groq",
            "ollama": "Ollama"
        }
        provider = provider_map.get(provider.lower(), "Google Gemini")

        # Set simple fields
        self.query_one("#settings-name", Input).value = name
        self.query_one("#settings-theme", Select).value = theme
        self.query_one("#settings-city", Input).value = city
        self.query_one("#settings-provider", Select).value = provider
        self.query_one("#settings-api-key", Input).value = api_key
        self.query_one("#settings-endpoint", Input).value = endpoint

        # Load models based on provider
        self.update_models_dropdown(provider, model)

    def update_models_dropdown(self, provider: str, current_model: str = "") -> None:
        """Updates the models dropdown based on the provider and selects the correct value."""
        model_select = self.query_one("#settings-model-select", Select)
        custom_input = self.query_one("#settings-custom-model-input", Input)
        custom_label = self.query_one("#settings-custom-model-label", Label)

        options = RECOMMENDED_MODELS.get(provider, [("Custom Model...", "custom")])
        model_select.set_options(options)

        # Check if the current model is in the recommended options
        matched_value = None
        for name, value in options:
            if value == current_model:
                matched_value = value
                break

        if current_model == "":
            # Set to recommended default
            model_select.value = options[0][1]
            custom_input.visible = False
            custom_label.visible = False
        elif matched_value is not None:
            model_select.value = matched_value
            custom_input.visible = False
            custom_label.visible = False
        else:
            # Custom model
            model_select.value = "custom"
            custom_input.value = current_model
            custom_input.visible = True
            custom_label.visible = True

    def on_select_changed(self, event: Select.Changed) -> None:
        """Handles changes to provider and model selection dropdowns."""
        if event.select.id == "settings-provider":
            new_provider = event.value
            if new_provider and new_provider != "Select option":
                self.update_models_dropdown(new_provider, "")
        elif event.select.id == "settings-model-select":
            custom_input = self.query_one("#settings-custom-model-input", Input)
            custom_label = self.query_one("#settings-custom-model-label", Label)
            if event.value == "custom":
                custom_input.visible = True
                custom_label.visible = True
                custom_input.focus()
            else:
                custom_input.visible = False
                custom_label.visible = False

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "settings-save-btn":
            self.save_settings()
        elif event.button.id == "settings-reset-btn":
            # Reset to defaults
            self.query_one("#settings-name", Input).value = "Developer"
            self.query_one("#settings-theme", Select).value = "cheerful & witty"
            self.query_one("#settings-city", Input).value = ""
            self.query_one("#settings-provider", Select).value = "Google Gemini"
            self.query_one("#settings-api-key", Input).value = ""
            self.query_one("#settings-endpoint", Input).value = ""
            self.update_models_dropdown("Google Gemini", "")
            self.app.notify("Fields reset to defaults. Click Apply to save.", title="Settings")

    def save_settings(self) -> None:
        """Saves values to ConfigManager and notifies user."""
        name = self.query_one("#settings-name", Input).value.strip()
        theme = self.query_one("#settings-theme", Select).value
        city = self.query_one("#settings-city", Input).value.strip()
        provider = self.query_one("#settings-provider", Select).value
        model_select_val = self.query_one("#settings-model-select", Select).value
        custom_model_val = self.query_one("#settings-custom-model-input", Input).value.strip()
        api_key = self.query_one("#settings-api-key", Input).value.strip()
        endpoint = self.query_one("#settings-endpoint", Input).value.strip()

        # Decide final model value
        if model_select_val == "custom":
            model = custom_model_val
        else:
            model = model_select_val

        # Save settings
        self.config_manager.set("user.name", name)
        self.config_manager.set("user.theme", theme)
        self.config_manager.set("weather.city", city)
        self.config_manager.set("ai.provider", provider)
        self.config_manager.set("ai.model", model)
        self.config_manager.set("ai.api_key", api_key)
        self.config_manager.set("ai.endpoint", endpoint)

        # Notify & display success feedback
        feedback = self.query_one("#settings-feedback-label", Static)
        feedback.update("[bold green]✓ Settings applied successfully![/bold green]")
        self.app.notify("System configuration updated.", title="Settings")

        # Clear feedback after 3 seconds
        self.set_timer(3.0, lambda: feedback.update(""))
