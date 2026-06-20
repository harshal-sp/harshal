import os
import sys
import shutil
import subprocess
import datetime
import tempfile
from typing import Optional
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.markdown import Markdown

from harshal.core.notes_store import (
    add_note, list_notes, search_notes, read_note, delete_note,
    update_note, get_notes_dir, migrate_from_db, get_notes_count,
    ensure_notes_dir,
)

app = typer.Typer(help="Manage notes with Glow markdown renderer")
console = Console()


def _do_open_glow():
    """Core logic for opening Glow TUI."""
    if not _check_glow():
        return

    notes_dir = get_notes_dir()
    glow = _find_glow()

    console.print(f"[cyan]Opening Glow in {notes_dir}...[/cyan]")
    try:
        subprocess.run([glow, str(notes_dir)], cwd=str(notes_dir))
    except KeyboardInterrupt:
        pass


@app.callback(invoke_without_command=True)
def notes_callback(ctx: typer.Context):
    """Open Glow TUI to browse notes when no subcommand is given."""
    if ctx.invoked_subcommand is None:
        _do_open_glow()


def _find_glow() -> str:
    """Find glow executable in PATH."""
    glow = shutil.which("glow")
    if glow:
        return glow
    # Common fallback locations
    for p in [
        Path.home() / "go" / "bin" / "glow",
        Path("/usr/local/bin/glow"),
        Path("/opt/homebrew/bin/glow"),
    ]:
        if p.is_file():
            return str(p)
    return ""


def _check_glow() -> bool:
    """Check if glow is installed, print warning if not."""
    glow = _find_glow()
    if not glow:
        console.print("[yellow]Glow is not installed.[/yellow]")
        console.print("[dim]Install it from: https://github.com/charmbracelet/glow[/dim]")
        console.print("[dim]Or run: curl -sS https://raw.githubusercontent.com/charmbracelet/glow/main/install.sh | sh[/dim]")
        return False
    return True


GLOW_INFO = """\
[bold cyan]What is Glow?[/bold cyan]

Glow is a terminal-based markdown reader by [link=https://github.com/charmbracelet]Charmbracelet[/link],
designed from the ground up to bring out the beauty and power of the CLI.

  - Browse and read .md files with style in your terminal
  - TUI mode: run [bold]glow[/bold] to discover local markdown files
  - CLI mode: [bold]glow README.md[/bold] to render any file
  - Fetch from GitHub, GitLab, or HTTP URLs
  - Word wrapping, paging, dark/light themes
  - Config via [bold]glow.yml[/bold] or [bold]glow config[/bold]

[bold cyan]Learn more:[/bold cyan] https://github.com/charmbracelet/glow
"""


def _get_install_commands() -> dict:
    """Return install commands keyed by OS."""
    return {
        "Windows": "winget install charmbracelet.glow",
        "macOS": "brew install glow",
        "Linux (Debian/Ubuntu)": "sudo apt-get install -y glow",
        "Linux (Fedora/RHEL)": "sudo dnf install -y glow",
        "Linux (Arch)": "sudo pacman -S --noconfirm glow",
        "Go": "go install github.com/charmbracelet/glow/v2@latest",
        "All platforms": "https://github.com/charmbracelet/glow/releases",
    }


def _detect_os() -> str:
    if sys.platform == "win32":
        return "Windows"
    elif sys.platform == "darwin":
        return "macOS"
    return "Linux"


def _try_install_glow() -> bool:
    """Try to install Glow using the best available package manager."""
    os_name = _detect_os()

    if os_name == "Windows":
        for cmd in [
            ["winget", "install", "charmbracelet.glow", "--accept-package-agreements", "--accept-source-agreements"],
            ["choco", "install", "glow", "-y"],
            ["scoop", "install", "glow"],
        ]:
            tool = cmd[0]
            if shutil.which(tool):
                console.print(f"[dim]Using {tool}...[/dim]")
                res = subprocess.run(cmd, capture_output=True, text=True)
                if res.returncode == 0:
                    console.print(f"[green]Glow installed via {tool}.[/green]")
                    return True
                console.print(f"[yellow]{tool} failed, trying next...[/yellow]")

    elif os_name == "macOS":
        if shutil.which("brew"):
            console.print("[dim]Using Homebrew...[/dim]")
            res = subprocess.run(["brew", "install", "glow"], capture_output=True, text=True)
            if res.returncode == 0:
                console.print("[green]Glow installed via Homebrew.[/green]")
                return True

    else:
        for cmds in [
            ["sudo", "apt-get", "install", "-y", "glow"],
            ["sudo", "dnf", "install", "-y", "glow"],
            ["sudo", "pacman", "-S", "--noconfirm", "glow"],
        ]:
            tool = cmds[1] if len(cmds) > 1 else cmds[0]
            if shutil.which(tool) or (tool == "apt-get" and shutil.which("apt-get")):
                console.print(f"[dim]Using {tool}...[/dim]")
                res = subprocess.run(cmds, capture_output=True, text=True)
                if res.returncode == 0:
                    console.print(f"[green]Glow installed via {tool}.[/green]")
                    return True

    return False


@app.command("install")
def install_glow_cmd(
    show: bool = typer.Option(False, "--show", "-s", help="Show install commands without installing")
):
    """Show what Glow is and install it."""
    from rich.panel import Panel
    from rich.columns import Columns
    from rich.markdown import Markdown as RichMarkdown

    console.print(Panel(GLOW_INFO, title="Glow - Markdown Renderer for the Terminal", border_style="cyan", padding=(1, 2)))

    if show:
        console.print("[bold]Install Glow manually on your system:[/bold]\n")
        cmds = _get_install_commands()
        for label, cmd in cmds.items():
            console.print(f"  [cyan]{label}:[/cyan]")
            console.print(f"    [green]{cmd}[/green]")
        console.print()
        return

    if _find_glow():
        glow = _find_glow()
        console.print("[green]Glow is already installed![/green]")
        try:
            res = subprocess.run([glow, "--version"], capture_output=True, text=True, timeout=5)
            if res.stdout:
                console.print(f"[dim]{res.stdout.strip()}[/dim]")
        except Exception:
            pass
        console.print("[dim]Run: harshal notes open[/dim]")
        return

    console.print(f"[cyan]Installing Glow for {_detect_os()}...[/cyan]\n")
    if _try_install_glow():
        glow = _find_glow()
        if glow:
            console.print(f"\n[green]Glow is ready![/green] Run: [bold]harshal notes open[/bold]")
        else:
            console.print("\n[yellow]Installed but not in PATH. Restart your terminal and try again.[/yellow]")
    else:
        console.print("\n[yellow]Auto-install failed. Install manually:[/yellow]")
        cmds = _get_install_commands()
        for label, cmd in cmds.items():
            console.print(f"  [cyan]{label}:[/cyan] [green]{cmd}[/green]")


@app.command("add")
def add(
    content: str = typer.Argument(..., help="The content of the note (markdown supported)"),
    tags: Optional[str] = typer.Option(None, "--tags", "-t", help="Comma-separated tags")
):
    """Save a new markdown note."""
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
    filepath = add_note(content, tag_list)
    console.print(f"[green]Note saved:[/green] {filepath.name}")


@app.command("new")
def new_note(
    tags: Optional[str] = typer.Option(None, "--tags", "-t", help="Comma-separated tags"),
    edit: bool = typer.Option(False, "--edit", "-e", help="Open in $EDITOR for multi-line input")
):
    """Interactively create a new note. Prompts for title and content."""
    from rich.panel import Panel

    console.print(Panel("[bold cyan]Create New Note[/bold cyan]", border_style="cyan"))

    try:
        title = console.input("[bold yellow]Title (first line): [/bold yellow]").strip()
        if not title:
            console.print("[yellow]Cancelled.[/yellow]")
            return

        if edit:
            import tempfile
            editor = os.environ.get("EDITOR", os.environ.get("VISUAL", "notepad"))
            with tempfile.NamedTemporaryFile(suffix=".md", mode="w", delete=False, encoding="utf-8") as f:
                f.write(f"# {title}\n\n")
                tmp_path = f.name

            try:
                subprocess.run([editor, tmp_path])
                content = Path(tmp_path).read_text(encoding="utf-8").strip()
            finally:
                Path(tmp_path).unlink(missing_ok=True)

            if not content or content == f"# {title}":
                console.print("[yellow]No content entered. Cancelled.[/yellow]")
                return
        else:
            console.print("[dim]Enter your note (press Enter twice to finish):[/dim]")
            lines = []
            empty_count = 0
            while True:
                try:
                    line = console.input()
                    if line == "":
                        empty_count += 1
                        if empty_count >= 2:
                            break
                        lines.append("")
                    else:
                        empty_count = 0
                        lines.append(line)
                except EOFError:
                    break

            body = "\n".join(lines).strip()
            content = f"# {title}\n\n{body}" if body else f"# {title}"

        tag_input = tags
        if not tag_input:
            tag_input = console.input("[bold yellow]Tags (comma-separated, or Enter to skip): [/bold yellow]").strip()

        tag_list = [t.strip() for t in tag_input.split(",") if t.strip()] if tag_input else []

        filepath = add_note(content, tag_list)
        console.print(f"\n[green]Note saved:[/green] {filepath.name}")
        console.print(f"[dim]Dir: {get_notes_dir()}[/dim]")

    except (KeyboardInterrupt, EOFError):
        console.print("\n[yellow]Cancelled.[/yellow]")


@app.command("open")
def open_glow():
    """Open Glow TUI to browse and read all notes."""
    _do_open_glow()


@app.command("render")
def render(
    filename: str = typer.Argument(..., help="Note filename to render"),
    width: int = typer.Option(80, "--width", "-w", help="Output width for word wrapping")
):
    """Render a single note with Glow."""
    if not _check_glow():
        return

    note = read_note(filename)
    if not note:
        console.print(f"[red]Note not found: {filename}[/red]")
        return

    glow = _find_glow()
    filepath = note["filepath"]

    try:
        subprocess.run([glow, "-w", str(width), filepath])
    except KeyboardInterrupt:
        pass


@app.command("list")
def list_cmd(
    limit: int = typer.Option(30, "--limit", "-l", help="Maximum notes to display"),
    tag: Optional[str] = typer.Option(None, "--tag", "-t", help="Filter by tag")
):
    """List all saved notes."""
    notes = list_notes(tag=tag, limit=limit)

    if not notes:
        console.print("[yellow]No notes found. Create one with: harshal notes add <content>[/yellow]")
        return

    table = Table(title="Notes", show_header=True, header_style="bold magenta")
    table.add_column("#", style="dim cyan", justify="right", width=4)
    table.add_column("Date", style="blue", width=12)
    table.add_column("Tags", style="green", width=15)
    table.add_column("Preview", style="white")

    for i, note in enumerate(notes, 1):
        tags_str = ", ".join(note["tags"]) if note["tags"] else "-"
        preview = note["preview"][:70]
        if len(note["preview"]) > 70:
            preview += "..."
        date_str = note["date"][:10] if note["date"] else "?"
        table.add_row(str(i), date_str, tags_str, preview)

    console.print(table)
    console.print(f"\n[dim]Total: {len(notes)} note(s) | Dir: {get_notes_dir()}[/dim]")


@app.command("search")
def search(
    query: str = typer.Argument(..., help="Search query")
):
    """Search notes by content or tags."""
    results = search_notes(query)

    if not results:
        console.print(f"[yellow]No notes found matching: '{query}'[/yellow]")
        return

    console.print(f"[cyan]Found {len(results)} matching note(s):[/cyan]\n")

    for note in results:
        tags_str = f" [green]Tags: {', '.join(note['tags'])}[/green]" if note["tags"] else ""
        header = f"[bold cyan]{note['filename']}[/bold cyan] [dim]({note['date'][:10]})[/dim]{tags_str}"
        console.print(Panel(note["content"][:500], title=header, title_align="left", border_style="blue"))


@app.command("view")
def view(
    filename: str = typer.Argument(..., help="Note filename (or partial name)")
):
    """View a note's full content with Rich markdown rendering."""
    note = read_note(filename)
    if not note:
        console.print(f"[red]Note not found: {filename}[/red]")
        return

    tags_str = f" [green]Tags: {', '.join(note['tags'])}[/green]" if note["tags"] else ""
    console.print(f"[bold cyan]{note['filename']}[/bold cyan] [dim]{note['date'][:10]}[/dim]{tags_str}")
    console.print(Markdown(note["content"]))


@app.command("edit")
def edit(
    filename: str = typer.Argument(..., help="Note filename (or partial name)"),
    content: Optional[str] = typer.Option(None, "--content", "-c", help="New content (markdown)"),
    tags: Optional[str] = typer.Option(None, "--tags", "-t", help="New comma-separated tags")
):
    """Update an existing note."""
    note = read_note(filename)
    if not note:
        console.print(f"[red]Note not found: {filename}[/red]")
        return

    if content is None:
        console.print("[yellow]Provide --content to update the note body.[/yellow]")
        return

    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else None
    result = update_note(note["filename"], content, tag_list)

    if result:
        console.print(f"[green]Updated: {note['filename']}[/green]")
    else:
        console.print("[red]Failed to update note.[/red]")


@app.command("delete")
def delete(
    filename: str = typer.Argument(..., help="Note filename (or partial name)")
):
    """Delete a note."""
    note = read_note(filename)
    if not note:
        console.print(f"[red]Note not found: {filename}[/red]")
        return

    confirm = typer.confirm(f"Delete '{note['filename']}'?", default=False)
    if not confirm:
        console.print("[yellow]Cancelled.[/yellow]")
        return

    if delete_note(note["filename"]):
        console.print(f"[green]Deleted: {note['filename']}[/green]")
    else:
        console.print("[red]Failed to delete note.[/red]")


@app.command("summarize")
def summarize(
    count: int = typer.Option(10, "--count", "-c", help="Number of recent notes to summarize")
):
    """Use AI to summarize recent notes and extract main ideas/action items."""
    from harshal.core.ai_engine import AIEngine
    from harshal.core.config import ConfigManager

    notes = list_notes(limit=count)
    if not notes:
        console.print("[yellow]No recent notes available to summarize.[/yellow]")
        return

    config_manager = ConfigManager()
    ai_engine = AIEngine(config_manager)

    notes_lines = []
    for idx, note in enumerate(notes):
        date_str = note["date"][:16] if note["date"] else "unknown"
        notes_lines.append(f"Note {idx+1} ({date_str}): {note['content'][:300]}")

    notes_text = "\n\n".join(notes_lines)

    prompt = (
        f"The user has saved the following recent notes:\n\n"
        f"{notes_text}\n\n"
        f"Please generate a very brief, high-level summary of these notes, extracting key themes, "
        f"action items, or insights. Keep the summary structured in bullet points and very concise."
    )

    console.print("[cyan]Generating AI summary of your recent notes...[/cyan]\n")

    from harshal.commands.ai import stream_ai_response
    messages = [{"role": "user", "content": prompt}]
    stream_ai_response(messages, ai_engine, use_tools=False)


@app.command("journal")
def journal():
    """Launch a guided journaling session. Generates AI prompt, collects reflection."""
    from harshal.core.ai_engine import AIEngine
    from harshal.core.config import ConfigManager

    config_manager = ConfigManager()
    ai_engine = AIEngine(config_manager)

    console.print("[cyan]Generating today's journaling prompt...[/cyan]")

    prompt_gen_query = (
        "Generate one short, thought-provoking journaling question (under 20 words) for the user to reflect on. "
        "Do not include any prefix, greeting, or markdown. Just the question itself."
    )

    fallback_prompt = "What is one thing that made you smile today, and why?"
    prompt_text = fallback_prompt

    try:
        litellm_lib = ai_engine._get_litellm()
        params = ai_engine.resolve_llm_params()
        system_prompt = ai_engine.get_system_prompt()

        response = litellm_lib.completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": prompt_gen_query}
            ],
            stream=False,
            **params
        )
        if response.choices and response.choices[0].message.content:
            prompt_text = response.choices[0].message.content.strip().strip('"')
    except Exception:
        pass

    console.print(Panel(prompt_text, title="Daily Journal Prompt", border_style="magenta"))

    try:
        reflection = console.input("[bold yellow]Your Reflection: [/bold yellow]").strip()
        if not reflection:
            console.print("[yellow]Journal session aborted (empty reflection).[/yellow]")
            return

        mood = console.input("[bold yellow]Current Mood (e.g., happy, tired, focused, anxious, neutral): [/bold yellow]").strip()
        if not mood:
            mood = "neutral"
    except (KeyboardInterrupt, EOFError):
        console.print("\n[yellow]Journal session cancelled.[/yellow]")
        return

    response_query = (
        f"The user completed a journaling prompt: '{prompt_text}'.\n"
        f"Their mood: {mood}\n"
        f"Their reflection: {reflection}\n\n"
        f"Please write a short, warm, and encouraging reply (1-2 sentences). "
        f"Acknowledge their thoughts with kindness and positivity."
    )

    console.print("\n[cyan]Saving entry and consulting AI...[/cyan]\n")

    from harshal.commands.ai import stream_ai_response
    messages = [{"role": "user", "content": response_query}]
    ai_response = stream_ai_response(messages, ai_engine, use_tools=False)

    journal_content = (
        f"# Journal Entry\n\n"
        f"**Prompt:** {prompt_text}\n\n"
        f"**Mood:** {mood}\n\n"
        f"**Reflection:**\n\n{reflection}\n\n"
        f"**AI Response:**\n\n{ai_response}"
    )

    filepath = add_note(journal_content, ["journal", mood])
    console.print(f"\n[green]Journal entry saved: {filepath.name}[/green]")


@app.command("review")
def review(
    analyze: bool = typer.Option(False, "--analyze", "-a", help="AI analysis of journal trends"),
    limit: int = typer.Option(5, "--limit", "-l", help="Number of journal entries to show")
):
    """Review past journal entries."""
    all_notes = list_notes(limit=200)
    journal_entries = [n for n in all_notes if "journal" in n.get("tags", [])]

    if not journal_entries:
        console.print("[yellow]No journal entries found. Start journaling with: harshal notes journal[/yellow]")
        return

    journal_entries = journal_entries[:limit]

    if analyze:
        from harshal.core.ai_engine import AIEngine
        from harshal.core.config import ConfigManager

        config_manager = ConfigManager()
        ai_engine = AIEngine(config_manager)

        console.print("[cyan]Analyzing your journal entries for patterns and trends...[/cyan]\n")

        all_entries = []
        for entry in reversed(journal_entries):
            all_entries.append(f"Date: {entry['date']}\n{entry['content'][:500]}")

        entries_text = '\n===Next Entry===\n'.join(all_entries)
        prompt = (
            f"Here are the user's recent daily journal entries:\n\n"
            f"{entries_text}\n\n"
            f"Please analyze these entries. Summarize the user's prevailing moods, recurring themes, "
            f"achievements, or worries. Provide a brief, warm, 3-4 sentence analysis that highlights "
            f"positive trends and offers supportive advice."
        )

        from harshal.commands.ai import stream_ai_response
        messages = [{"role": "user", "content": prompt}]
        stream_ai_response(messages, ai_engine, use_tools=False)
        return

    console.print("[cyan]Recent journal entries:[/cyan]\n")
    for entry in journal_entries:
        date_str = entry["date"][:16] if entry["date"] else "unknown"
        console.print(Panel(
            entry["content"][:300],
            title=f"Journal Entry - {date_str}",
            title_align="left",
            border_style="magenta"
        ))


@app.command("dir")
def notes_dir():
    """Show the notes directory path."""
    d = get_notes_dir()
    count = get_notes_count()
    console.print(f"[cyan]Notes directory:[/cyan] {d}")
    console.print(f"[cyan]Total notes:[/cyan] {count}")
    console.print(f"[dim]Open with: glow {d}[/dim]")


@app.command("migrate")
def migrate():
    """Migrate existing SQLite notes to file-based storage."""
    console.print("[cyan]Migrating notes from database to files...[/cyan]")
    count = migrate_from_db()
    if count > 0:
        console.print(f"[green]Migrated {count} note(s) to {get_notes_dir()}[/green]")
    else:
        console.print("[yellow]No notes to migrate (already up to date or database empty).[/yellow]")


@app.command("note")
def note(
    content: str = typer.Argument(..., help="Quick note content"),
    tags: Optional[str] = typer.Option(None, "--tags", "-t", help="Comma-separated tags")
):
    """Quick shortcut to save a note."""
    tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
    filepath = add_note(content, tag_list)
    console.print(f"[green]Saved:[/green] {filepath.name}")
