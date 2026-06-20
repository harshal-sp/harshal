import time
import json
import random
import typer
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from harshal.core.platform_utils import play_sound

app = typer.Typer(help="Core commands to spark joy and motivation")
console = Console()

def load_data_file(filename: str):
    """Load JSON files from the package data directory."""
    path = Path(__file__).parent.parent / "data" / filename
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return None

@app.command("inspire")
def inspire(
    type_opt: Optional[str] = typer.Option(None, "--type", "-t", help="Force specific type of inspiration: 'quote' or 'joke'")
):
    """
    Get a dose of inspiration: either a random quote or a programmer dad joke.
    """
    quotes = load_data_file("quotes.json")
    jokes = load_data_file("dad_jokes.json")
    
    # Decide which one to show
    mode = type_opt.lower() if type_opt else random.choice(["quote", "joke"])
    
    if mode == "quote" and quotes:
        item = random.choice(quotes)
        console.print(Panel(
            f"[italic]\"{item['quote']}\"[/italic]\n\n[bold green]— {item['author']}[/bold green] [dim]({item['category']})[/dim]",
            title="✨ Words of Wisdom",
            border_style="green",
            expand=False
        ))
    elif mode == "joke" and jokes:
        item = random.choice(jokes)
        console.print(Panel(
            f"[bold yellow]{item['setup']}[/bold yellow]",
            title="💬 Harshal says...",
            border_style="yellow",
            expand=False
        ))
        
        # Dramatic pause for delivery
        time.sleep(1.5)
        
        console.print(f"\n   [bold green]➜ {item['delivery']}[/bold green] 🤖🎉")
        play_sound("info")
    else:
        # Fallback if files aren't loaded or invalid type
        console.print("[italic]\"The best way to predict the future is to invent it.\"[/italic]\n— Alan Kay")

@app.command("fortune")
def fortune():
    """
    Open a fortune cookie and reveal your fortune with ASCII art!
    """
    art_data = load_data_file("ascii_art.json")
    fortunes = load_data_file("fortunes.json")
    
    cookie_art = art_data.get("cookie", []) if art_data else []
    fortune_text = random.choice(fortunes) if fortunes else "A beautiful, bug-free codebase is in your near future."
    
    if cookie_art:
        # Print cookie art line by line
        for line in cookie_art:
            # Prevent backslash at the end of a line from escaping Rich closing tags
            display_line = line + " " if line.endswith("\\") else line
            console.print(f"[bold yellow]{display_line}[/bold yellow]")
            
    console.print()
    
    # Open sound effect
    play_sound("info")
    time.sleep(0.5)
    
    console.print(Panel(
        f"[bold magenta]🥠 Fortune Reveal:[/bold magenta]\n[italic]{fortune_text}[/italic]",
        border_style="magenta",
        expand=False
    ))

@app.command("celebrate")
def celebrate():
    """
    Trigger a celebration chime and a beautiful confetti burst in your terminal.
    """
    art_data = load_data_file("ascii_art.json")
    confetti_art = art_data.get("confetti", []) if art_data else []
    
    play_sound("success")
    
    colors = ["red", "yellow", "green", "blue", "magenta", "cyan"]
    
    if confetti_art:
        for line in confetti_art:
            # Color each character randomly or line by line
            colored_line = Text()
            for char in line:
                if char in ["*", ".", "O", "\\", "/", "|", "-"]:
                    colored_line.append(char, style=f"bold {random.choice(colors)}")
                else:
                    colored_line.append(char)
            console.print(colored_line)
            time.sleep(0.1)
            
    console.print(Panel(
        "[bold gold1]🎉 Woohoo! Celebrating your accomplishments! Keep shining! ✨[/bold gold1]",
        border_style="gold1",
        expand=False
    ))
