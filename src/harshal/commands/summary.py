import os
import sys
import typer
from rich.panel import Panel
from rich.markdown import Markdown
from harshal.core.console import console
from harshal.core.ai import query_ai
from harshal.core.database import add_xp

app = typer.Typer(help="Summarization tools")

def read_clipboard() -> str | None:
    """Read contents from clipboard if pyperclip is installed."""
    try:
        import pyperclip
        return pyperclip.paste()
    except ImportError:
        console.print("[warning]Clipboard support requires 'pyperclip'. Install it with `pip install \"harshal[system]\"`[/warning]")
        return None
    except Exception as e:
        console.print(f"[warning]Failed to read from clipboard: {e}[/warning]")
        return None

@app.callback(invoke_without_command=True)
def summary(
    ctx: typer.Context,
    path: str = typer.Argument(None, help="Path to file to summarize"),
    clipboard: bool = typer.Option(False, "--clipboard", "-c", help="Summarize clipboard contents"),
):
    """Summarize a file, clipboard text, or piped standard input using AI."""
    if ctx.invoked_subcommand is not None:
        return

    text_to_summarize = ""
    source_name = ""
    
    # 1. Check stdin pipe
    if not sys.stdin.isatty():
        text_to_summarize = sys.stdin.read()
        source_name = "Piped Standard Input"
        
    # 2. Check file path
    elif path:
        if not os.path.exists(path):
            console.print(f"[danger]Error: File not found at '{path}'[/danger]")
            raise typer.Exit(1)
        if os.path.isdir(path):
            console.print(f"[danger]Error: '{path}' is a directory, not a file.[/danger]")
            raise typer.Exit(1)
            
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                # Read up to 20,000 characters to prevent huge token consumption
                text_to_summarize = f.read(20000)
                source_name = os.path.basename(path)
                if f.read(1):  # there's more content
                    console.print("[info]Note: File is very large. Only the first 20,000 characters will be summarized.[/info]")
        except Exception as e:
            console.print(f"[danger]Error reading file: {e}[/danger]")
            raise typer.Exit(1)
            
    # 3. Check clipboard
    elif clipboard:
        clip_text = read_clipboard()
        if not clip_text:
            raise typer.Exit(1)
        text_to_summarize = clip_text[:20000]
        source_name = "Clipboard Contents"
        
    else:
        # Prompt user if no input is provided
        confirm_clip = typer.confirm("No file path or piped input provided. Summarize clipboard contents?")
        if confirm_clip:
            clip_text = read_clipboard()
            if not clip_text:
                raise typer.Exit(1)
            text_to_summarize = clip_text[:20000]
            source_name = "Clipboard Contents"
        else:
            console.print("[warning]Please provide a file path, run with -c, or pipe content to the command.[/warning]")
            raise typer.Exit(0)
            
    if not text_to_summarize.strip():
        console.print("[warning]The input content is empty. Nothing to summarize.[/warning]")
        raise typer.Exit(0)
        
    prompt = (
        f"Generate a concise summary of the following text from {source_name}. "
        "Highlight the key takeaways in a bulleted list and provide a 1-sentence TL;DR at the top. "
        f"Content:\n{text_to_summarize}"
    )
    
    with console.status("[accent]Generating summary...[/accent]"):
        ai_summary = query_ai(prompt)
        
    console.print(Panel(Markdown(ai_summary), title=f"📝 Summary of {source_name}", border_style="green"))
    add_xp("summarized_content", 15)
