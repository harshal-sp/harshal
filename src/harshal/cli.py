import sys
try:
    sys.stdout.reconfigure(errors="replace")
    sys.stderr.reconfigure(errors="replace")
except Exception:
    pass

import typer
from harshal.core.database import init_db
from harshal.commands import (
    ai, config_cmd, todo, notes, timer, morning, joy,
    weather, system_cmd, random_cmd, search, git_cmd,
    dev_tools, summary, creative, gamification, share, agent, safe_cmd, mcp_cmd,
    ide, docker
)

app = typer.Typer(
    name="harshal",
    help=(
        "Harshal - Your AI-powered Terminal Productivity Companion\n\n"
        "Notes with Glow, IDE with LazyVim, Docker management,\n"
        "AI chat, and more -- all from your terminal.\n\n"
        "Quick start:\n"
        "  harshal              Launch the TUI dashboard\n"
        "  harshal chat         Start AI chat\n"
        "  harshal notes new    Create a note\n"
        "  harshal notes open   Browse notes with Glow\n"
        "  harshal ide          Launch LazyVim IDE\n"
        "  harshal docker       Launch LazyDocker\n"
        "  harshal guide        Full command reference"
    ),
)

@app.callback(invoke_without_command=True)
def main(ctx: typer.Context):
    """
    Initialize database and run Harshal CLI.
    """
    init_db()
    if ctx.invoked_subcommand is None:
        import sys
        if sys.stdout.isatty():
            try:
                from harshal.ui.tui import HarshalTUIApp
                tui_app = HarshalTUIApp()
                tui_app.run()
                return
            except Exception:
                pass

        from harshal.ui.console import console
        from rich.panel import Panel
        from rich.align import Align

        welcome_logo = (
            " █    █  █████  ████   █████  █   █  █████  █     \n"
            " █    █  █   █  █   █  █      █   █  █   █  █     \n"
            " ██████  █████  ████   █████  █████  █████  █     \n"
            " █    █  █   █  █ █        █  █   █  █   █  █     \n"
            " █    █  █   █  █  ██  █████  █   █  █   █  █████ \n"
        )

        console.print()
        console.print(Panel(
            Align.center(
                f"[primary]{welcome_logo}[/primary]\n"
                f"[bold secondary]Your AI-powered Terminal Productivity Companion[/bold secondary]\n\n"
                f"[muted]Try:[/muted] [bold info]harshal chat[/bold info] [muted]|[/muted] "
                f"[bold info]harshal notes new[/bold info] [muted]|[/muted] "
                f"[bold info]harshal ide[/bold info] [muted]|[/muted] "
                f"[bold info]harshal docker[/bold info] [muted]|[/muted] "
                f"[bold info]harshal guide[/bold info]"
            ),
            border_style="primary",
            expand=False,
            padding=(1, 4)
        ))
        console.print()

        console_help = ctx.get_help()
        console.print(console_help)

@app.command("dashboard", help="Start the interactive fullscreen TUI dashboard environment")
def start_tui():
    """Launch the fullscreen console dashboard window."""
    from harshal.ui.tui import HarshalTUIApp
    tui_app = HarshalTUIApp()
    tui_app.run()

@app.command("play", help="Launch the Retro Arcade Hub (Snake, Typist, Memory Match)")
def start_game():
    """Launch the Retro Arcade Hub with three games."""
    import pathlib
    from textual.app import App, ComposeResult
    from harshal.ui.tui_screens.game import GameScreen

    _CSS = pathlib.Path(__file__).parent / "ui" / "tui.tcss"

    class GameOnlyApp(App):
        CSS_PATH = str(_CSS)
        def compose(self) -> ComposeResult:
            yield GameScreen()

    GameOnlyApp().run()

@app.command("bootstrap", help="Setup and configure system executable environment paths and shell integration")
def run_bootstrap():
    """Setup and configure system executable environment paths."""
    from harshal.core.installer import bootstrap_paths
    bootstrap_paths()

# Register command modules as Typer sub-apps
app.add_typer(ai.app, name="ai", help="AI assistant (chat, ask, explain logs)")
app.add_typer(config_cmd.app, name="config", help="Configuration settings and API keys")
app.add_typer(todo.app, name="todo", help="Task management, streaks, priorities")
app.add_typer(notes.app, name="notes", help="Markdown notes with Glow renderer")
app.add_typer(timer.app, name="timer", help="Pomodoro focus sessions")
app.add_typer(joy.app, name="joy", help="Developer humor, fortune cookies, celebrations")
app.add_typer(weather.app, name="weather", help="Weather conditions with AI commentary")
app.add_typer(system_cmd.app, name="system", help="Hardware specs and resource monitoring")
app.add_typer(random_cmd.app, name="random", help="Passwords, UUIDs, excuses, lorem ipsum")
app.add_typer(search.app, name="search", help="Web search and article summaries")
app.add_typer(git_cmd.app, name="git", help="Smart Git commits, diff analysis, Git Buddy")
app.add_typer(dev_tools.app, name="dev", help="Regex, cheatsheets, shell history debug")
app.add_typer(summary.app, name="summary", help="Summarize clipboard or text file contents")
app.add_typer(creative.app, name="creative", help="ASCII art, coding trivia, stories")
app.add_typer(gamification.app, name="leveling", help="XP leveling, streaks, achievements")
app.add_typer(share.app, name="share", help="Pastebin upload, QR codes")
app.add_typer(agent.app, name="agent", help="ReAct shell automation agent")
app.add_typer(safe_cmd.app, name="safe", help="Encrypted credentials vault")
app.add_typer(mcp_cmd.app, name="mcp", help="Model Context Protocol servers")
app.add_typer(ide.app, name="ide", help="LazyVim IDE with auto-install")
app.add_typer(docker.app, name="docker", help="LazyDocker container management")

# Root-level shortcut commands
app.command("ask", help="Query AI directly")(ai.ask)
app.command("chat", help="Start AI chat session")(ai.chat)
app.command("note", help="Quick save a note")(notes.note)
app.command("new", help="Create a new note interactively")(notes.new_note)
app.command("morning", help="Daily morning dashboard briefing")(morning.morning)
app.command("pomodoro", help="Start Pomodoro focus session")(timer.pomodoro)
app.command("glow", help="Open Glow TUI to browse notes")(notes.open_glow)
app.command("docker", help="Open LazyDocker to manage containers")(docker.docker_callback)

# Joy shortcuts
app.command("inspire", help="Show inspiring quote or developer joke")(joy.inspire)
app.command("fortune", help="Open a digital fortune cookie")(joy.fortune)
app.command("celebrate", help="Trigger a celebration burst")(joy.celebrate)

# Dev tools shortcuts
app.command("oops", help="Explain last failed command error")(dev_tools.oops)
app.command("vibecheck", help="Check developer frustration from shell history")(dev_tools.vibecheck)
app.command("cheat", help="Generate cheatsheet for a topic")(dev_tools.cheat)
app.command("regex", help="Generate regex from natural language")(dev_tools.regex)
app.command("codegraph", help="Generate codebase structure graph")(dev_tools.codegraph)
app.command("systema", help="AI diagnostics on system specs")(system_cmd.systema)
app.command("gitbuddy", help="Launch Git Buddy assistant")(git_cmd.buddy)


@app.command("guide", help="Show the full command reference and user guide")
def show_guide():
    """Display a categorized, scannable guide to all Harshal commands."""
    from rich.panel import Panel
    from rich.table import Table
    from harshal.ui.console import console
    from harshal import __version__

    # Header
    console.print(Panel(
        f"[bold primary]Harshal Guide[/bold primary]  [dim]v{__version__}[/dim]\n"
        "[dim]Your AI-powered terminal companion for notes, IDE, Docker, and more.[/dim]",
        border_style="primary", padding=(0, 2)
    ))

    # What is Harshal
    console.print(Panel(
        "[bold]What is Harshal?[/bold]\n"
        "AI-powered terminal productivity companion. Create markdown notes with Glow,\n"
        "code with LazyVim, manage Docker containers, chat with AI, and 20+ tools.",
        border_style="cyan", padding=(0, 2)
    ))

    # Getting Started
    console.print()
    t = Table(title="Getting Started (try these first)", border_style="green", show_header=True, padding=(0, 1))
    t.add_column("Command", style="bold green", width=28)
    t.add_column("What it does", style="white")
    t.add_row("harshal", "Launch the TUI dashboard")
    t.add_row("harshal chat", "Start an AI chat session")
    t.add_row("harshal notes new", "Create your first note")
    t.add_row("harshal notes open", "Browse notes in Glow TUI")
    t.add_row("harshal ide", "Launch LazyVim IDE")
    t.add_row("harshal docker", "Manage Docker containers")
    t.add_row("harshal guide", "Show this guide")
    console.print(t)

    # Notes & Glow
    console.print()
    t = Table(title="Notes & Glow", border_style="cyan", show_header=True, padding=(0, 1))
    t.add_column("Command", style="bold cyan", width=28)
    t.add_column("Description", style="white")
    t.add_row("harshal notes new", "Interactive note creation (prompts for title/content)")
    t.add_row("harshal notes new --edit", "Create note in $EDITOR (vi/nano)")
    t.add_row('harshal notes add "text"', "Quick save a markdown note")
    t.add_row('harshal note "text"', "Quick save shortcut (same as add)")
    t.add_row("harshal notes open", "Browse all notes in Glow TUI")
    t.add_row("harshal notes list", "List notes in a table")
    t.add_row("harshal notes search <q>", "Search notes by content or tags")
    t.add_row("harshal notes view <file>", "View a note with Rich markdown")
    t.add_row("harshal notes install", "Show what Glow is and install it")
    t.add_row("harshal notes journal", "AI-guided journaling session")
    t.add_row("harshal notes migrate", "Migrate old SQLite notes to files")
    console.print(t)

    # LazyVim IDE
    console.print()
    t = Table(title="LazyVim IDE", border_style="magenta", show_header=True, padding=(0, 1))
    t.add_column("Command", style="bold magenta", width=28)
    t.add_column("Description", style="white")
    t.add_row("harshal ide", "Launch LazyVim (auto-installs if needed)")
    t.add_row("harshal ide install", "Install LazyVim config")
    t.add_row("harshal ide update", "Update LazyVim plugins")
    t.add_row("harshal ide config", "Open LazyVim config directory")
    t.add_row("harshal ide status", "Check Neovim + LazyVim status")
    console.print(t)

    # Docker Management
    console.print()
    t = Table(title="Docker Management", border_style="blue", show_header=True, padding=(0, 1))
    t.add_column("Command", style="bold blue", width=28)
    t.add_column("Description", style="white")
    t.add_row("harshal docker", "Launch LazyDocker TUI")
    t.add_row("harshal docker install", "Show info + auto-install LazyDocker")
    t.add_row("harshal docker install --show", "Show install commands only")
    t.add_row("harshal docker status", "Check Docker + LazyDocker status")
    console.print(t)

    # AI Companion
    console.print()
    t = Table(title="AI Companion", border_style="yellow", show_header=True, padding=(0, 1))
    t.add_column("Command", style="bold yellow", width=28)
    t.add_column("Description", style="white")
    t.add_row("harshal chat", "Interactive TUI chat session")
    t.add_row('harshal ask "question"', "Direct AI question")
    t.add_row("harshal agent", "ReAct shell executor (executes commands)")
    t.add_row("harshal summary", "Summarize clipboard contents")
    t.add_row("harshal config setup", "Configure AI provider + API keys")
    console.print(t)

    # Productivity
    console.print()
    t = Table(title="Productivity", border_style="green", show_header=True, padding=(0, 1))
    t.add_column("Command", style="bold green", width=28)
    t.add_column("Description", style="white")
    t.add_row("harshal todo", "Manage tasks, streaks, priorities")
    t.add_row("harshal timer", "Pomodoro focus timer")
    t.add_row("harshal morning", "Daily morning briefing dashboard")
    t.add_row("harshal search <query>", "Web search and article summaries")
    t.add_row("harshal weather", "Weather with AI commentary")
    console.print(t)

    # Developer Tools
    console.print()
    t = Table(title="Developer Tools", border_style="bright_blue", show_header=True, padding=(0, 1))
    t.add_column("Command", style="bold bright_blue", width=28)
    t.add_column("Description", style="white")
    t.add_row("harshal git / gitbuddy", "Git Buddy assistant")
    t.add_row("harshal oops", "Explain last failed command")
    t.add_row("harshal vibecheck", "Shell history mood check")
    t.add_row("harshal cheat <topic>", "Generate cheatsheet")
    t.add_row("harshal regex <desc>", "Generate regex from description")
    t.add_row("harshal system", "Hardware specs and resource load")
    t.add_row("harshal systema", "AI diagnostics on system")
    t.add_row("harshal codegraph", "Codebase structure graph")
    console.print(t)

    # Fun & Utility
    console.print()
    t = Table(title="Fun & Utility", border_style="bright_magenta", show_header=True, padding=(0, 1))
    t.add_column("Command", style="bold bright_magenta", width=28)
    t.add_column("Description", style="white")
    t.add_row("harshal inspire", "Developer quotes and jokes")
    t.add_row("harshal fortune", "Digital fortune cookie")
    t.add_row("harshal celebrate", "Celebration burst animation")
    t.add_row("harshal random", "Random string, password, UUID, lorem")
    t.add_row("harshal share", "Pastebin upload and QR codes")
    t.add_row("harshal safe", "Encrypted credentials vault")
    console.print(t)

    # TUI Keyboard Shortcuts
    console.print()
    console.print(Panel(
        "[bold]TUI Dashboard Shortcuts:[/bold]\n"
        "  Ctrl+D Dashboard   Ctrl+C Chat       Ctrl+T Todo\n"
        "  Ctrl+N Notes       Ctrl+P Timer      Ctrl+G Game\n"
        "  Ctrl+S System      Ctrl+O Settings   Ctrl+Q Quit\n\n"
        "[bold]Notes Screen:[/bold]\n"
        "  Ctrl+N New Note    Ctrl+E Edit/Preview  Ctrl+K Save\n"
        "  Ctrl+G Open Glow   / Focus List",
        title="Keyboard Shortcuts", border_style="accent"
    ))

    # AI Configuration
    console.print()
    console.print(Panel(
        "[bold]Configure AI:[/bold]\n"
        "  Run [bold]harshal config setup[/bold] to set your LLM provider and API key.\n"
        "  Supports: Google Gemini, OpenAI, Anthropic, Groq, Ollama (local).\n\n"
        "[bold]Chat Slash Commands:[/bold]\n"
        "  /model <name>     Switch model\n"
        "  /provider <name>  Switch provider\n"
        "  /theme <name>     Change personality\n"
        "  /clear            Clear conversation\n"
        "  /help             Show chat help",
        title="AI Configuration", border_style="secondary"
    ))


if __name__ == "__main__":
    app()
