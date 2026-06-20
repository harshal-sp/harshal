from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical, ScrollableContainer
from textual.widgets import Static, Input, Button, Label, ListView, ListItem
from textual.worker import get_current_worker
from textual.binding import Binding
from rich.markdown import Markdown
from rich.panel import Panel
import uuid
import os
import sys

from harshal.core.config import ConfigManager
from harshal.core.ai_engine import AIEngine
from harshal.core.database import query_db, execute_db
from harshal.commands.ai import get_theme_meta

CODE_AGENT_SYSTEM_PROMPT = (
    "You are Harshal, an expert AI Code Assistant (similar to KiloCode/OpenCode). "
    "Your goal is to help the user design, write, debug, and understand code in their repository. "
    "Always output syntactically correct, modern, and production-grade code. "
    "Structure your responses clearly, and analyze the codebase structure whenever appropriate."
)

REACT_AGENT_SYSTEM_PROMPT = (
    "You are Harshal, an expert terminal ReAct (Reasoning and Acting) agent. "
    "Your task is to help the user achieve their goals by generating shell commands. "
    f"The user's OS is {sys.platform}. "
    "You operate in a loop: Thought -> Action -> Observation.\n\n"
    "Format your responses exactly like this:\n"
    "Thought: [Explain your reasoning on what to do next]\n"
    "Action: [A single shell command to run]\n\n"
    "OR when you have achieved the goal or cannot proceed:\n"
    "Thought: [Explain why you are done]\n"
    "Answer: [Summarize the final result or output]\n\n"
    "Keep thoughts short and concise. Never output multiple thoughts/actions at once."
)

SKILLS_LIST = [
    ("🧬 AlphaFold DB", "Fetch protein predicted structures"),
    ("🧬 dbSNP DB", "Map genetic variants (rsIDs/coordinates)"),
    ("🧬 ClinVar DB", "Pathogenicity & clinical significance"),
    ("🧬 gnomAD DB", "Allele frequencies & genetic constraints"),
    ("🧬 GTEx DB", "Genotype-Tissue RNA expression data"),
    ("🧬 Ensembl DB", "VEP consequences & sequences"),
    ("🔬 ChEMBL DB", "Bioactive molecule & drug targets info"),
    ("📊 UCSC Conserv.", "Evolutionary conservation & TFBS"),
    ("🗺️ Code Graph", "Map codebase structures with graphifyy"),
    ("🧪 Clinical Trials", "Clinical trials search from FDA/Gov"),
]

MCP_SERVERS_LIST = [
    ("🔌 StitchMCP", "General workspace designer"),
    ("🔌 Supabase MCP", "Search docs, execute SQL & edge functions"),
    ("🔌 Netlify MCP", "Manage netlify projects and deployments"),
    ("🔌 SeqThinking", "Sequential reasoning and analysis"),
]


class CommandRunnerWidget(Static):
    """Inline command executor for the ReAct Agent in Chat TUI."""
    
    def __init__(self, command: str, chat_screen):
        super().__init__()
        self.command = command
        self.chat_screen = chat_screen
        self.executed = False
        
    def compose(self) -> ComposeResult:
        yield Label(f"💡 Agent requests permission to run:\n[cyan]▶ {self.command}[/cyan]", classes="cmd-runner-text")
        with Horizontal(classes="cmd-runner-buttons"):
            yield Button("Run Command", id="run-btn", variant="success")
            yield Button("Reject", id="reject-btn", variant="error")
            
    def on_button_pressed(self, event: Button.Pressed) -> None:
        if self.executed:
            return
            
        btn_id = event.button.id
        if btn_id == "run-btn":
            self.executed = True
            self.query_one("#run-btn").disabled = True
            self.query_one("#reject-btn").disabled = True
            self.query_one(".cmd-runner-text").update(f"⏳ Running command in shell: [cyan]{self.command}[/cyan]...")
            self.chat_screen.run_worker(self.execute_command())
        elif btn_id == "reject-btn":
            self.executed = True
            self.query_one("#run-btn").disabled = True
            self.query_one("#reject-btn").disabled = True
            self.query_one(".cmd-runner-text").update(f"❌ Command rejected by user: [dim]{self.command}[/dim]")
            
            # Send rejection observation
            obs = "Observation: Command rejected by user. Please try a different command or approach."
            self.chat_screen.append_message_bubble("You", "Observation: Command rejected.", "user")
            execute_db(
                "INSERT INTO messages (session_id, role, content) VALUES (?, 'user', ?)",
                (self.chat_screen.active_session, obs)
            )
            
            # Request next AI response
            thinking_bubble = self.chat_screen.append_message_bubble(self.chat_screen.ai_name, "*Thinking...*", "assistant")
            self.chat_screen.run_worker(self.chat_screen.fetch_ai_response(thinking_bubble))

    async def execute_command(self) -> None:
        import subprocess
        import sys
        import asyncio
        
        shell_executable = "powershell.exe" if sys.platform == "win32" else None
        
        def run():
            try:
                res = subprocess.run(
                    self.command,
                    shell=True,
                    text=True,
                    capture_output=True,
                    executable=shell_executable
                )
                return res.returncode, res.stdout, res.stderr
            except Exception as e:
                return -1, "", f"Execution error: {e}"
                
        code, stdout, stderr = await asyncio.to_thread(run)
        
        out_display = ""
        if stdout:
            out_display += f"STDOUT:\n{stdout[:1000]}"
        if stderr:
            out_display += f"\nSTDERR:\n{stderr[:500]}"
        if not out_display:
            out_display = "(No output)"
            
        self.query_one(".cmd-runner-text").update(
            f"✓ Executed: [cyan]{self.command}[/cyan]\n"
            f"[dim]Exit Code: {code}[/dim]\n"
            f"[white]{out_display}[/white]"
        )
        
        # Format and append observation
        obs = f"Observation: Exit Code {code}\nSTDOUT:\n{stdout[:1000]}\nSTDERR:\n{stderr[:500]}"
        execute_db(
            "INSERT INTO messages (session_id, role, content) VALUES (?, 'user', ?)",
            (self.chat_screen.active_session, obs)
        )
        
        # Trigger next AI thinking step
        thinking_bubble = self.chat_screen.append_message_bubble(self.chat_screen.ai_name, "*Thinking...*", "assistant")
        self.chat_screen.run_worker(self.chat_screen.fetch_ai_response(thinking_bubble))


class ChatScreen(Container):
    """The interactive AI Companion workspace screen."""

    BINDINGS = [
        Binding("/", "focus_input", "Focus Input", show=False),
        Binding("ctrl+n", "new_session", "New Chat", show=False),
        Binding("ctrl+r", "clear_chat", "Clear Chat", show=False),
    ]

    def compose(self) -> ComposeResult:
        with Horizontal():
            # Left panel: Sessions
            with Vertical(id="sessions-sidebar"):
                yield Label("💬 Sessions", id="sessions-header")
                yield ListView(id="sessions-list")
                yield Button("New Chat", id="new-session-btn", variant="primary")
            
            # Center panel: Conversation
            with Vertical(id="chat-area"):
                yield ScrollableContainer(id="chat-history")
                with Horizontal(id="chat-input-bar"):
                    yield Input(placeholder="Ask Harshal anything... (Type /clear to reset)", id="chat-input")
                    yield Button("Send", id="chat-send-btn", variant="success")
                    
            # Right panel: Agent Workspace Options
            with Vertical(id="tools-sidebar"):
                yield Label("⚙️ Agent Workspace", id="tools-header")
                yield Label("Choose Mode:", classes="tools-section-title")
                yield ListView(id="mode-selector-list")
                
                yield Label("🛠️ Active Skills", classes="tools-section-title")
                yield ScrollableContainer(id="skills-list-container")
                
                yield Label("🔌 MCP Servers", classes="tools-section-title")
                yield ScrollableContainer(id="mcp-list-container")

    def on_mount(self) -> None:
        self.config_manager = ConfigManager()
        self.ai_engine = AIEngine(self.config_manager)
        self.active_session = "default"
        self.active_mode = "chat"
        
        theme = self.config_manager.get("user.theme", "cheerful & witty")
        meta = get_theme_meta(theme)
        self.ai_name = meta.get("name", "Harshal")
        
        # Start MCP servers dynamically in background
        try:
            from harshal.core.mcp import MCPManager
            MCPManager().start_all()
        except Exception:
            pass
        
        # Ensure default session exists in database
        execute_db("INSERT OR IGNORE INTO sessions (id, name) VALUES ('default', 'General Chat')")
        
        self.refresh_sessions_list()
        self.populate_tools_sidebar()
        self.load_session_history()

    def on_unmount(self) -> None:
        """Stop all running MCP servers on unmount."""
        try:
            from harshal.core.mcp import MCPManager
            MCPManager().stop_all()
        except Exception:
            pass

    def populate_tools_sidebar(self) -> None:
        """Populates the right sidebar mode selector, skills, and MCP items."""
        # Populate modes
        mode_list = self.query_one("#mode-selector-list", ListView)
        mode_list.clear()
        
        mode_chat = ListItem(Label("💬 General Chat"), id="mode-chat")
        mode_code = ListItem(Label("💻 Code Assistant"), id="mode-code")
        mode_agent = ListItem(Label("🤖 ReAct Shell Agent"), id="mode-agent")
        
        mode_list.append(mode_chat)
        mode_list.append(mode_code)
        mode_list.append(mode_agent)
        
        # Populate skills list dynamically
        skills_container = self.query_one("#skills-list-container", ScrollableContainer)
        skills_container.query("*").remove()
        
        try:
            from harshal.core.tools import get_active_tool_schemas
            schemas = get_active_tool_schemas()
        except Exception:
            schemas = []
            
        added_skills = 0
        for schema in schemas:
            func = schema.get("function", {})
            name = func.get("name", "")
            desc = func.get("description", "")
            # Skip MCP tools from active skills list
            if name.startswith("mcp_"):
                continue
            skills_container.mount(Static(f"[bold cyan]🛠️ {name}[/bold cyan]\n[dim]{desc}[/dim]", classes="tool-item-label"))
            added_skills += 1
            
        if added_skills == 0:
            skills_container.mount(Static("[dim]No active skills found[/dim]", classes="tool-item-label"))
            
        # Populate MCP list dynamically from configuration
        mcp_container = self.query_one("#mcp-list-container", ScrollableContainer)
        mcp_container.query("*").remove()
        
        try:
            from harshal.core.mcp import MCPManager
            mcp_mgr = MCPManager()
            config = mcp_mgr.load_config()
            configured_servers = config.get("mcpServers", {})
            
            if not configured_servers:
                mcp_container.mount(Static("[dim]No MCP servers configured[/dim]", classes="tool-item-label"))
            else:
                for name, s_config in configured_servers.items():
                    is_active = name in mcp_mgr.sessions
                    status_color = "green" if is_active else "yellow"
                    status_text = "Connected" if is_active else "Offline"
                    cmd_line = f"{s_config.get('command')} {' '.join(s_config.get('args', []))}"
                    mcp_container.mount(Static(
                        f"[bold {status_color}]🔌 {name}[/bold {status_color}] [dim]({status_text})[/dim]\n[dim]{cmd_line[:40]}[/dim]", 
                        classes="tool-item-label"
                    ))
        except Exception as e:
            mcp_container.mount(Static(f"[danger]Error loading MCP: {e}[/danger]", classes="tool-item-label"))

    def refresh_sessions_list(self) -> None:
        """Fetches active chat sessions and displays them in the list."""
        sessions = query_db("SELECT * FROM sessions ORDER BY created_at DESC")
        list_view = self.query_one("#sessions-list", ListView)
        list_view.clear()
        
        for s in sessions:
            lbl = Label(f"💬 {s['name']}", id=f"sess-{s['id']}")
            item = ListItem(lbl)
            item.session_id = s["id"]
            list_view.append(item)

    def load_session_history(self) -> None:
        """Loads and renders the history for the active session."""
        history_container = self.query_one("#chat-history", ScrollableContainer)
        history_container.query("*").remove()
        
        messages = query_db(
            "SELECT role, content FROM messages WHERE session_id = ? ORDER BY id ASC",
            (self.active_session,)
        )
        
        theme = self.config_manager.get("user.theme", "cheerful & witty")
        meta = get_theme_meta(theme)
        self.ai_name = meta.get("name", "Harshal")
        
        # Add welcome message if history is empty
        if not messages:
            welcome_msg = meta.get("welcome_message", "Hello! How can I help you today?")
            self.append_message_bubble(self.ai_name, welcome_msg, "assistant")
        else:
            for msg in messages:
                # Format system logs or agent commands/observations in general bubbles
                sender = "You" if msg["role"] == "user" else self.ai_name
                self.append_message_bubble(sender, msg["content"], msg["role"])
                
        # Scroll to bottom
        history_container.scroll_end(animate=False)

    def append_message_bubble(self, sender: str, content: str, role: str) -> Static:
        """Helper to append a formatted bubble to the history container."""
        history_container = self.query_one("#chat-history", ScrollableContainer)
        
        is_user = role == "user"
        css_class = "user-bubble" if is_user else "ai-bubble"
        
        markdown_content = f"**{sender}**\n\n{content}"
        bubble = Static(Markdown(markdown_content), classes=f"chat-bubble {css_class}")
        history_container.mount(bubble)
        return bubble

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        """Handles switching between sessions and changing agent modes."""
        list_id = event.list_view.id
        if list_id == "sessions-list":
            item = event.item
            if hasattr(item, "session_id"):
                self.active_session = item.session_id
                self.load_session_history()
        elif list_id == "mode-selector-list":
            selected_id = event.item.id
            if selected_id == "mode-chat":
                self.active_mode = "chat"
                self.app.notify("General Chat Mode Active", title="Agent Workspace")
            elif selected_id == "mode-code":
                self.active_mode = "code"
                self.app.notify("Code Assistant Mode Active", title="Agent Workspace")
            elif selected_id == "mode-agent":
                self.active_mode = "agent"
                self.app.notify("ReAct Shell Agent Active", title="Agent Workspace")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "chat-send-btn":
            self.submit_message()
        elif event.button.id == "new-session-btn":
            # Generate a new session
            new_id = str(uuid.uuid4())[:8]
            session_name = f"Chat {new_id}"
            execute_db("INSERT INTO sessions (id, name) VALUES (?, ?)", (new_id, session_name))
            self.active_session = new_id
            self.refresh_sessions_list()
            self.load_session_history()

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "chat-input":
            self.submit_message()

    def submit_message(self) -> None:
        input_widget = self.query_one("#chat-input", Input)
        user_text = input_widget.value.strip()
        if not user_text:
            return
            
        input_widget.value = ""
        
        if user_text.startswith("/"):
            parts = user_text.split(maxsplit=1)
            cmd = parts[0].lower()
            arg = parts[1].strip() if len(parts) > 1 else ""
            
            if cmd in ["/clear", "/reset"]:
                execute_db("DELETE FROM messages WHERE session_id = ?", (self.active_session,))
                self.load_session_history()
                self.app.notify("Conversation history cleared.", title="Chat")
                return
            elif cmd == "/help":
                help_text = (
                    "**Available Chat Commands:**\n\n"
                    "- `/model <name>`: Switch active model (e.g. `openai/gpt-4o-mini`, `gemini/gemini-2.5-flash`)\n"
                    "- `/provider <name>`: Switch provider (e.g. `openai`, `gemini`, `groq`, `ollama`)\n"
                    "- `/theme <name>`: Switch active theme / personality (e.g. `cute`, `cyber`, `serious`, `fun`)\n"
                    "- `/clear` or `/reset`: Clear current session conversation history\n"
                    "- `/help`: Show this command reference list"
                )
                self.append_message_bubble("System", f"**System Command Input:** `{user_text}`", "user")
                self.append_message_bubble(self.ai_name, help_text, "assistant")
                return
            elif cmd == "/model":
                self.append_message_bubble("System", f"**System Command Input:** `{user_text}`", "user")
                if not arg:
                    current_model = self.config_manager.get("ai.model", "default")
                    self.append_message_bubble("System", f"Current active model: `{current_model}`", "assistant")
                else:
                    self.config_manager.set("ai.model", arg)
                    self.append_message_bubble("System", f"✓ Model updated to: `{arg}`", "assistant")
                    self.app.notify(f"Model updated to {arg}", title="Configuration")
                return
            elif cmd == "/provider":
                self.append_message_bubble("System", f"**System Command Input:** `{user_text}`", "user")
                if not arg:
                    current_prov = self.config_manager.get("ai.provider", "Google Gemini")
                    self.append_message_bubble("System", f"Current active provider: `{current_prov}`", "assistant")
                else:
                    self.config_manager.set("ai.provider", arg)
                    self.config_manager.set("ai.model", "")
                    self.append_message_bubble("System", f"✓ Provider updated to: `{arg}` (Model reset to default)", "assistant")
                    self.app.notify(f"Provider updated to {arg}", title="Configuration")
                return
            elif cmd == "/theme":
                self.append_message_bubble("System", f"**System Command Input:** `{user_text}`", "user")
                if not arg:
                    current_theme = self.config_manager.get("user.theme", "cheerful & witty")
                    self.append_message_bubble("System", f"Current active theme: `{current_theme}`", "assistant")
                else:
                    self.config_manager.set("user.theme", arg)
                    self.append_message_bubble("System", f"✓ Personality theme updated to: **{arg}**", "assistant")
                    self.app.notify(f"Theme updated to {arg}", title="Configuration")
                    self.load_session_history()
                return
            else:
                self.append_message_bubble("System", f"**System Command Input:** `{user_text}`", "user")
                self.append_message_bubble("System", f"❌ Unknown slash command: `{cmd}`. Type `/help` for a list of commands.", "assistant")
                return
            
        # Append User Message to UI & DB
        self.append_message_bubble("You", user_text, "user")
        
        # If in ReAct agent mode, prefix with Goal: so agent knows it is the target goal
        db_payload = user_text
        if self.active_mode == "agent":
            db_payload = f"Goal: {user_text}"
            
        execute_db(
            "INSERT INTO messages (session_id, role, content) VALUES (?, 'user', ?)",
            (self.active_session, db_payload)
        )
        
        # Scroll to bottom
        history_container = self.query_one("#chat-history", ScrollableContainer)
        history_container.scroll_end()
        
        # Mount the thinking bubble
        thinking_bubble = self.append_message_bubble(self.ai_name, "*Thinking...*", "assistant")
        
        # Fetch AI response in the background worker
        self.run_worker(self.fetch_ai_response(thinking_bubble))

    async def fetch_ai_response(self, bubble_widget: Static) -> None:
        """Background worker to fetch completion from AIEngine."""
        worker = get_current_worker()
        
        # Fetch the complete chat history for this session
        db_messages = query_db(
            "SELECT role, content FROM messages WHERE session_id = ? ORDER BY id ASC",
            (self.active_session,)
        )
        
        messages = [{"role": m["role"], "content": m["content"]} for m in db_messages]
        
        # Query the AI Engine
        try:
            provider = self.config_manager.get("ai.provider", "Google Gemini")
            api_key = self.config_manager.get("ai.api_key", "").strip()
            
            # Check environment fallback
            env_map = {
                "openai": "OPENAI_API_KEY",
                "google gemini": "GEMINI_API_KEY",
                "gemini": "GEMINI_API_KEY",
                "anthropic": "ANTHROPIC_API_KEY",
                "groq": "GROQ_API_KEY"
            }
            env_var = env_map.get(provider.lower())
            has_env_key = env_var and os.environ.get(env_var)
            
            if provider.lower() != "ollama" and not api_key and not has_env_key:
                reply = (
                    f"⚠️ **AI API Key Required**\n\n"
                    f"You have selected **{provider}** as your AI provider, but no API key is set.\n\n"
                    f"Please run the interactive setup in a new terminal window:\n"
                    f"`harshal config setup`\n\n"
                    f"Or set the key directly using:\n"
                    f"`harshal config set ai.api_key YOUR_KEY`"
                )
            else:
                litellm_lib = self.ai_engine._get_litellm()
                params = self.ai_engine.resolve_llm_params()
                
                # Determine system prompt based on mode selector
                use_tools = True
                if self.active_mode == "code":
                    system_prompt = CODE_AGENT_SYSTEM_PROMPT
                elif self.active_mode == "agent":
                    system_prompt = REACT_AGENT_SYSTEM_PROMPT
                    use_tools = False
                else:
                    system_prompt = self.ai_engine.get_system_prompt()
                
                full_messages = [{"role": "system", "content": system_prompt}] + messages
                
                import asyncio
                import json
                from harshal.core.tools import get_active_tool_schemas, execute_tool
                
                loop_count = 0
                max_loops = 5
                reply = ""
                
                while loop_count < max_loops:
                    loop_count += 1
                    call_params = params.copy()
                    if use_tools:
                        tool_schemas = get_active_tool_schemas()
                        if tool_schemas:
                            call_params["tools"] = tool_schemas
                            call_params["tool_choice"] = "auto"
                            
                    def make_call():
                        return litellm_lib.completion(
                            messages=full_messages,
                            stream=False,
                            **call_params
                        )
                    
                    response = await asyncio.to_thread(make_call)
                    
                    if worker.is_cancelled:
                        return
                        
                    msg_obj = response.choices[0].message
                    reply = msg_obj.content or ""
                    
                    # Check for tool calls
                    if hasattr(msg_obj, "tool_calls") and msg_obj.tool_calls:
                        # Append assistant message containing the tool calls
                        t_calls = []
                        for tc in msg_obj.tool_calls:
                            # Convert to dict format expected by messages list
                            t_calls.append({
                                "id": tc.id,
                                "type": "function",
                                "function": {
                                    "name": tc.function.name,
                                    "arguments": tc.function.arguments
                                }
                            })
                        
                        assistant_msg = {
                            "role": "assistant",
                            "content": reply or None,
                            "tool_calls": t_calls
                        }
                        full_messages.append(assistant_msg)
                        
                        # Process tool calls
                        for tc in msg_obj.tool_calls:
                            name = tc.function.name
                            args_str = tc.function.arguments
                            try:
                                args = json.loads(args_str) if args_str else {}
                            except Exception:
                                args = {}
                                
                            self.app.notify(f"🔧 Executing: {name}", title="Tool Invocation")
                            
                            def run_t():
                                return execute_tool(name, args)
                            tool_output = await asyncio.to_thread(run_t)
                            
                            tool_msg = {
                                "role": "tool",
                                "name": name,
                                "tool_call_id": tc.id,
                                "content": tool_output
                            }
                            full_messages.append(tool_msg)
                        
                        # Run completion again with tool outputs, disabling tools for next loop
                        use_tools = False
                        continue
                    else:
                        break
        except Exception as e:
            reply = f"Error: Failed to fetch AI response. Please check your config. Details: {e}"

        if not worker.is_cancelled:
            # Parse command actions if in Agent mode
            action_match = None
            if self.active_mode == "agent":
                for line in reply.splitlines():
                    if line.strip().startswith("Action:"):
                        action_match = line.split(":", 1)[1].strip()
                        break
                        
                if action_match:
                    # Clean the action string out of printed text
                    clean_lines = [l for l in reply.splitlines() if not l.strip().startswith("Action:")]
                    reply = "\n".join(clean_lines).strip()
            
            # Update the thinking bubble in the UI
            bubble_widget.update(Markdown(f"**{self.ai_name}**\n\n{reply}"))
            
            # Save assistant response to DB
            execute_db(
                "INSERT INTO messages (session_id, role, content) VALUES (?, 'assistant', ?)",
                (self.active_session, reply)
            )
            
            # If we matched an action, mount the interactive executor widget
            if action_match:
                history_container = self.query_one("#chat-history", ScrollableContainer)
                runner = CommandRunnerWidget(action_match, self)
                history_container.mount(runner)
            
            # Scroll to bottom
            history_container = self.query_one("#chat-history", ScrollableContainer)
            history_container.scroll_end()

    def action_focus_input(self) -> None:
        self.query_one("#chat-input", Input).focus()

    def action_new_session(self) -> None:
        self.query_one("#new-session-btn", Button).press()

    def action_clear_chat(self) -> None:
        execute_db("DELETE FROM messages WHERE session_id = ?", (self.active_session,))
        self.load_session_history()
        self.app.notify("Conversation history cleared.", title="Chat")
