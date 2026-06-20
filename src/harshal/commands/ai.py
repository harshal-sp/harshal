import os
import json
import typer
from pathlib import Path
from typing import List, Dict, Any, Optional

from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.markdown import Markdown
from rich.text import Text

from harshal.core.config import ConfigManager
from harshal.core.ai_engine import AIEngine
from harshal.core.memory import ChatMemory
from harshal.core.tools import TOOL_SCHEMAS, execute_tool

app = typer.Typer(help="AI interface commands")
console = Console()

def check_or_prompt_api_key(config_manager: ConfigManager) -> None:
    """
    Ensures that the active provider's API key is set.
    If it is not set, prompts the user to select a provider and input the API key.
    """
    provider = config_manager.get("ai.provider", "Google Gemini")
    api_key = config_manager.get("ai.api_key", "").strip()
    
    # Check environment variable fallbacks first
    env_map = {
        "openai": "OPENAI_API_KEY",
        "google gemini": "GEMINI_API_KEY",
        "gemini": "GEMINI_API_KEY",
        "anthropic": "ANTHROPIC_API_KEY",
        "groq": "GROQ_API_KEY"
    }
    
    env_var = env_map.get(provider.lower())
    if (env_var and os.environ.get(env_var)) or provider.lower() == "ollama":
        return
        
    if not api_key:
        console.print(Panel(
            f"[bold yellow][!] AI Provider Configuration Required[/bold yellow]\n\n"
            f"You are starting an AI session, but no API key is configured.\n"
            f"Current provider: [cyan]{provider}[/cyan]\n\n"
            f"Please configure your provider and enter your API key to proceed.",
            title="Setup Required",
            border_style="yellow"
        ))
        
        # Ask if they want to change provider
        console.print("\n[bold]Choose AI Provider:[/bold]")
        console.print("  [1] Google Gemini")
        console.print("  [2] OpenAI")
        console.print("  [3] Anthropic")
        console.print("  [4] Groq (Fast LPU)")
        console.print("  [5] Ollama (Local Offline)")
        
        choice = typer.prompt("Select option [1-5, Enter to keep current]", default="").strip()
        
        if choice == "1":
            provider = "Google Gemini"
        elif choice == "2":
            provider = "OpenAI"
        elif choice == "3":
            provider = "Anthropic"
        elif choice == "4":
            provider = "Groq"
        elif choice == "5":
            provider = "Ollama"
            
        config_manager.set("ai.provider", provider)
        config_manager.set("ai.model", "") # Reset model to default
        
        if provider.lower() == "ollama":
            console.print("[green][OK] Selected Ollama local provider. No API key required![/green]\n")
            return
            
        # Re-check environment variables for new provider
        env_var = env_map.get(provider.lower())
        if env_var and os.environ.get(env_var):
            console.print(f"[green][OK] Detected {env_var} in environment variables![/green]\n")
            return
            
        # Prompt for key
        console.print(f"\nEnter your API key for [bold cyan]{provider}[/bold cyan]:")
        entered_key = typer.prompt("API Key", hide_input=True).strip()
        if not entered_key:
            console.print("[red]Setup cancelled. An API key is required to use AI features.[/red]")
            raise typer.Exit(1)
            
        config_manager.set("ai.api_key", entered_key)
        console.print(f"[green][OK] Configured provider [bold]{provider}[/bold] and saved key successfully![/green]\n")

def load_personality() -> dict:
    """Load personality configurations from the package data directory."""
    personality_path = Path(__file__).parent.parent / "data" / "personality.toml"
    if not personality_path.exists():
        return {}
    try:
        import tomllib
        with open(personality_path, "rb") as f:
            return tomllib.load(f)
    except ImportError:
        from harshal.core.config import tomllib as fallback_toml
        try:
            with open(personality_path, "r", encoding="utf-8") as f:
                return fallback_toml.loads(f.read())
        except Exception:
            return {}
    except Exception:
        return {}

def get_theme_meta(theme_name: str) -> Dict[str, Any]:
    """Resolves a theme name to its corresponding personality metadata."""
    personality = load_personality()
    theme_key = theme_name.lower()
    
    # Map CLI config theme names to TOML section names
    mapping = {
        "cheerful & witty": "fun",
        "fun & playful": "fun",
        "fun": "fun",
        "serious/professional": "serious",
        "serious": "serious",
        "retro-cyber": "cyber",
        "cyberpunk / hacker": "cyber",
        "cyber": "cyber",
        "cute & cozy": "cute",
        "cute": "cute"
    }
    
    mapped_key = mapping.get(theme_key, "fun")
    return personality.get(mapped_key, {
        "name": "Harshal",
        "color": "bold cyan",
        "emoji": "🤖",
        "welcome_message": "Hello! How can I help you today?",
        "system_prompt": "You are Harshal, a friendly CLI assistant."
    })

def stream_ai_response(
    messages: List[Dict[str, Any]], 
    ai_engine: AIEngine, 
    use_tools: bool = True
) -> str:
    """Streams the AI completion response, handles tool calls recursively, and updates memory."""
    litellm_lib = ai_engine._get_litellm()
    params = ai_engine.resolve_llm_params()
    system_prompt = ai_engine.get_system_prompt()

    # Build complete message history including system prompt
    full_messages = []
    if not messages or messages[0].get("role") != "system":
        full_messages.append({"role": "system", "content": system_prompt})
    full_messages.extend(messages)
    while True:
        # Prepare parameters for litellm
        call_params = params.copy()
        if use_tools:
            from harshal.core.tools import get_active_tool_schemas
            call_params["tools"] = get_active_tool_schemas()
            call_params["tool_choice"] = "auto"

        try:
            response = litellm_lib.completion(
                messages=full_messages,
                stream=True,
                **call_params
            )
        except Exception as e:
            err_msg = f"[AI Error: {str(e)}]\nPlease check your network connection, API key, and endpoint settings."
            console.print(f"\n[bold red]Error:[/bold red] {err_msg}")
            return err_msg

        tool_calls = []
        content = ""

        try:
            # Display streaming response using Rich Live Panel
            with Live(Panel(Markdown("Thinking..."), title="Harshal AI", border_style="magenta"), console=console, refresh_per_second=12) as live:
                for chunk in response:
                    delta = chunk.choices[0].delta if chunk.choices else None
                    if not delta:
                        continue

                    # Stream tool calls
                    if hasattr(delta, "tool_calls") and delta.tool_calls:
                        for tc in delta.tool_calls:
                            idx = tc.index
                            while len(tool_calls) <= idx:
                                tool_calls.append({
                                    "id": "",
                                    "type": "function",
                                    "function": {"name": "", "arguments": ""}
                                })
                            if tc.id:
                                tool_calls[idx]["id"] += tc.id
                            if tc.function:
                                if tc.function.name:
                                    tool_calls[idx]["function"]["name"] += tc.function.name
                                if tc.function.arguments:
                                    tool_calls[idx]["function"]["arguments"] += tc.function.arguments

                    # Stream regular text content
                    if hasattr(delta, "content") and delta.content:
                        content += delta.content
                        live.update(Panel(Markdown(content), title="Harshal AI", border_style="magenta"))
        except Exception as e:
            err_msg = f"[AI Error: {str(e)}]\nPlease check your network connection, API key, and endpoint settings."
            console.print(f"\n[bold red]Error:[/bold red] {err_msg}")
            return err_msg

        if tool_calls:
            # Append assistant message containing the tool calls
            assistant_msg = {
                "role": "assistant",
                "content": content or None,
                "tool_calls": tool_calls
            }
            full_messages.append(assistant_msg)
            messages.append(assistant_msg)

            # Process each tool call
            for tc in tool_calls:
                name = tc["function"]["name"]
                args_str = tc["function"]["arguments"]
                try:
                    args = json.loads(args_str) if args_str else {}
                except json.JSONDecodeError:
                    args = {}

                console.print(f"[dim cyan]🔧 Calling tool '{name}' with args: {args}...[/dim cyan]")
                tool_output = execute_tool(name, args)
                console.print(f"[dim green]🔧 Tool '{name}' returned: {tool_output}[/dim green]")

                tool_msg = {
                    "role": "tool",
                    "name": name,
                    "tool_call_id": tc["id"],
                    "content": tool_output
                }
                full_messages.append(tool_msg)
                messages.append(tool_msg)

            # Run completion again with the tool responses (disabling tools for next round to prevent loops)
            use_tools = False
            continue
        else:
            # We got a normal text response, return it
            return content

@app.command()
def ask(
    prompt: str = typer.Argument(..., help="Prompt to ask Harshal"),
    no_tools: bool = typer.Option(False, "--no-tools", help="Disable tool usage for this query")
):
    """
    Send a single prompt query to Harshal and get a streaming markdown response.
    """
    config_manager = ConfigManager()
    check_or_prompt_api_key(config_manager)
    ai_engine = AIEngine(config_manager)

    from harshal.core.mcp import MCPManager
    mcp_mgr = MCPManager()
    if not no_tools:
        mcp_mgr.start_all()

    try:
        messages = [{"role": "user", "content": prompt}]
        stream_ai_response(messages, ai_engine, use_tools=not no_tools)
    finally:
        if not no_tools:
            mcp_mgr.stop_all()

@app.command()
def chat(
    session: str = typer.Option("default", "--session", "-s", help="Chat session ID to load or create")
):
    """
    Start an interactive, multi-personality REPL session with Harshal.
    """
    from prompt_toolkit import PromptSession
    from prompt_toolkit.styles import Style

    config_manager = ConfigManager()
    check_or_prompt_api_key(config_manager)
    ai_engine = AIEngine(config_manager)
    memory = ChatMemory(session)

    from harshal.core.mcp import MCPManager
    mcp_mgr = MCPManager()
    mcp_mgr.start_all()

    try:
        # Initial personality lookup
        theme = config_manager.get("user.theme", "cheerful & witty")
        meta = get_theme_meta(theme)

        console.print(Panel(
            f"[bold {meta['color']}]{meta['emoji']} {meta['name']}[/bold {meta['color']}] theme loaded.\n"
            f"{meta['welcome_message']}\n\n"
            f"[dim]Type `/help` to see list of available slash commands or `/exit` to exit.[/dim]",
            title="Harshal REPL Session",
            border_style=meta['color']
        ))

        # Setup prompt session
        prompt_style = Style.from_dict({
            'prompt': 'ansicyan bold',
            'emoji': 'ansiwhite',
        })
        prompt_session = PromptSession()

        while True:
            theme = config_manager.get("user.theme", "cheerful & witty")
            meta = get_theme_meta(theme)
            
            prompt_text = f"{meta['emoji']} {meta['name']} > "
            
            try:
                user_input = prompt_session.prompt(prompt_text, style=prompt_style).strip()
            except (KeyboardInterrupt, EOFError):
                console.print(f"\n[bold yellow]Bye! {meta['emoji']}[/bold yellow]")
                break

            if not user_input:
                continue

            # Handle slash commands
            if user_input.startswith("/"):
                parts = user_input.split(maxsplit=1)
                cmd = parts[0].lower()
                arg = parts[1].strip() if len(parts) > 1 else ""

                if cmd in ["/exit", "/quit"]:
                    console.print(f"[bold yellow]Exiting chat session. Take care! {meta['emoji']}[/bold yellow]")
                    break
                
                elif cmd == "/help":
                    console.print(
                        "[bold]Available commands:[/bold]\n"
                        "  [cyan]/model <name>[/cyan]     - Change AI model (e.g., openai/gpt-4o-mini, gemini/gemini-1.5-flash)\n"
                        "  [cyan]/provider <name>[/cyan]  - Change provider (e.g., openai, gemini, groq, ollama, anthropic)\n"
                        "  [cyan]/theme <name>[/cyan]     - Change personality theme (e.g., cute, cyber, serious, fun)\n"
                        "  [cyan]/clear[/cyan]            - Clear conversation history\n"
                        "  [cyan]/share[/cyan]            - Export, upload chat history to dpaste.org & print QR code\n"
                        "  [cyan]/mcp[/cyan]              - List configured MCP servers & active tools\n"
                        "  [cyan]/help[/cyan]             - Show this help message\n"
                        "  [cyan]/exit[/cyan]             - Exit the session"
                    )
                
                elif cmd == "/model":
                    if not arg:
                        current_model = config_manager.get("ai.model", "default")
                        console.print(f"Current model: [cyan]{current_model}[/cyan]")
                    else:
                        config_manager.set("ai.model", arg)
                        console.print(f"Model updated to: [bold green]{arg}[/bold green]")
                
                elif cmd == "/provider":
                    if not arg:
                        current_prov = config_manager.get("ai.provider", "Google Gemini")
                        console.print(f"Current provider: [cyan]{current_prov}[/cyan]")
                    else:
                        config_manager.set("ai.provider", arg)
                        # Automatically reset model so fallback maps correctly
                        config_manager.set("ai.model", "")
                        console.print(f"Provider updated to: [bold green]{arg}[/bold green] (Model reset to default)")
                
                elif cmd == "/theme":
                    if not arg:
                        current_theme = config_manager.get("user.theme", "cheerful & witty")
                        console.print(f"Current theme: [cyan]{current_theme}[/cyan]")
                    else:
                        config_manager.set("user.theme", arg)
                        meta = get_theme_meta(arg)
                        console.print(f"Theme updated to: [bold {meta['color']}]{arg}[/bold {meta['color']}]")
                
                elif cmd == "/clear":
                    memory.clear()
                    console.print("[bold yellow]Conversation history cleared for this session.[/bold yellow]")

                elif cmd == "/share":
                    from harshal.commands.share import share_session
                    share_session(session)

                elif cmd == "/mcp":
                    from harshal.commands.mcp_cmd import list_servers
                    list_servers()
                
                else:
                    console.print(f"[bold red]Unknown command:[/bold red] {cmd}. Type `/help` for list.")
                continue

            # Save message and query
            memory.add_message("user", user_input)
            messages = memory.get_messages_for_llm()

            response_content = stream_ai_response(messages, ai_engine, use_tools=True)
            memory.add_message("assistant", response_content)
    finally:
        mcp_mgr.stop_all()
