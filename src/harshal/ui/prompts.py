import sys

try:
    from prompt_toolkit import PromptSession
    from prompt_toolkit.completion import WordCompleter
    from prompt_toolkit.history import InMemoryHistory
    from prompt_toolkit.auto_suggest import AutoSuggestFromHistory
    from prompt_toolkit.styles import Style
    HAS_PROMPT_TOOLKIT = True
except ImportError:
    HAS_PROMPT_TOOLKIT = False

def get_prompt_style(theme_name: str):
    """
    Returns prompt_toolkit Style definition styled for active theme colors.
    """
    if not HAS_PROMPT_TOOLKIT:
        return None
        
    styles = {
        "fun": Style.from_dict({
            "username": "#FF69B4 bold",
            "at": "#FFD700",
            "host": "#FF00FF bold",
            "pound": "#00BFFF",
        }),
        "serious": Style.from_dict({
            "username": "#FFFFFF bold",
            "at": "#708090",
            "host": "#708090 bold",
            "pound": "#FFFFFF",
        }),
        "cyber": Style.from_dict({
            "username": "#39FF14 bold",
            "at": "#00FFFF",
            "host": "#BD00FF bold",
            "pound": "#00FFFF",
        }),
        "cute": Style.from_dict({
            "username": "#FFB7C5 bold",
            "at": "#E0B0FF",
            "host": "#F4C2C2 bold",
            "pound": "#AEC6CF",
        })
    }
    return styles.get(theme_name, styles["fun"])

def get_prompt_message(theme_name: str):
    """
    Returns styled segments list for prompt_toolkit prompt construction.
    """
    if not HAS_PROMPT_TOOLKIT:
        return ""
        
    messages = {
        "fun": [
            ("class:username", "harshal"),
            ("class:at", " 🦄 "),
            ("class:host", "chat"),
            ("class:pound", " › "),
        ],
        "serious": [
            ("class:username", "harshal"),
            ("class:at", " › "),
        ],
        "cyber": [
            ("class:username", "harshal"),
            ("class:at", "@"),
            ("class:host", "cyber-repl"),
            ("class:pound", " $ "),
        ],
        "cute": [
            ("class:username", "harshal"),
            ("class:at", " 🌸 ✿ "),
        ]
    }
    return messages.get(theme_name, messages["fun"])

def run_repl(chat_callback=None, initial_model="gpt-4o", get_history_callback=None):
    """
    Launches interactive chat REPL session using prompt_toolkit with slash commands
    support. Handles fallback to standard prompt if library missing.
    """
    from harshal.ui.console import console, current_theme_name, print_info, print_warning, print_error, print_success
    
    current_model = initial_model
    session_history = []
    
    if not HAS_PROMPT_TOOLKIT:
        print_warning("prompt_toolkit is not installed. Falling back to basic prompt loop.")
        
    print_success("Interactive session started! Type [bold]/help[/bold] for commands.")
    
    completer = None
    session = None
    if HAS_PROMPT_TOOLKIT:
        completer = WordCompleter([
            "/exit", "/clear", "/model", "/history", "/help",
            "gpt-4o", "claude-3-5-sonnet", "gemini-1.5-pro", "llama3", "local"
        ], ignore_case=True)
        
        session = PromptSession(
            history=InMemoryHistory(),
            auto_suggest=AutoSuggestFromHistory(),
            completer=completer
        )
        
    while True:
        try:
            theme = current_theme_name
            
            if HAS_PROMPT_TOOLKIT:
                prompt_style = get_prompt_style(theme)
                prompt_message = get_prompt_message(theme)
                user_input = session.prompt(
                    prompt_message,
                    style=prompt_style
                ).strip()
            else:
                prompt_str = "harshal > "
                if theme == "cyber":
                    prompt_str = "harshal@cyber-repl $ "
                elif theme == "cute":
                    prompt_str = "harshal 🌸 ✿ "
                user_input = input(prompt_str).strip()
                
            if not user_input:
                continue
                
            # Parse commands
            if user_input.startswith("/"):
                parts = user_input.split()
                cmd = parts[0].lower()
                args = parts[1:]
                
                if cmd == "/exit":
                    print_info("Goodbye!")
                    break
                elif cmd == "/clear":
                    console.clear()
                    continue
                elif cmd == "/help":
                    console.print("\n[bold primary]Available Slash Commands:[/bold primary]")
                    console.print("  [bold secondary]/exit[/bold secondary]      - Exit the interactive chat.")
                    console.print("  [bold secondary]/clear[/bold secondary]     - Clear the terminal screen.")
                    console.print("  [bold secondary]/model[/bold secondary]     - Change or view the active AI model.")
                    console.print("  [bold secondary]/history[/bold secondary]   - Print the chat message history.")
                    console.print("  [bold secondary]/help[/bold secondary]      - Show this help menu.\n")
                    continue
                elif cmd == "/model":
                    if args:
                        current_model = args[0]
                        print_success(f"Model switched to: [bold accent]{current_model}[/bold accent]")
                    else:
                        print_info(f"Current model: [bold accent]{current_model}[/bold accent]")
                    continue
                elif cmd == "/history":
                    hist = get_history_callback() if get_history_callback else session_history
                    if not hist:
                        print_info("No history in this session yet.")
                    else:
                        console.print("\n[bold primary]Session History:[/bold primary]")
                        for idx, entry in enumerate(hist, 1):
                            role = entry.get("role", "user").upper()
                            content = entry.get("content", "")
                            role_color = "secondary" if role == "USER" else "accent"
                            console.print(f"  [{role_color}]{role}:[/{role_color}] {content}")
                        console.print()
                    continue
                else:
                    print_error(f"Unknown command: {cmd}. Type /help for help.")
                    continue
                    
            session_history.append({"role": "user", "content": user_input})
            
            if chat_callback:
                try:
                    response = chat_callback(user_input, model=current_model)
                    if response:
                        console.print(f"\n[accent]AI:[/accent] {response}\n")
                        session_history.append({"role": "assistant", "content": response})
                except Exception as e:
                    print_error(f"Error getting AI response: {e}")
            else:
                response = f"Echo (Model: {current_model}): {user_input}"
                console.print(f"\n[accent]AI:[/accent] {response}\n")
                session_history.append({"role": "assistant", "content": response})
                
        except KeyboardInterrupt:
            print_info("\nUse /exit to quit.")
        except EOFError:
            print_info("\nGoodbye!")
            break
        except Exception as e:
            print_error(f"REPL Error: {e}")
