import json
import os
import re
import urllib.request
import random
import typer
from rich.panel import Panel
from rich.table import Table
from rich.markdown import Markdown
from harshal.core.console import console
from harshal.core.ai import query_ai
from harshal.core.database import add_xp

app = typer.Typer(help="Creative, fun, and gaming tools")

# Built-in 5x5 ASCII block font for offline banner generator
ASCII_FONT = {
    'A': [" ▄▀▀▄ ", "█▄▄▄█", "█   █", "█   █"],
    'B': ["█▀▀▄ ", "█▄▄▀ ", "█  █ ", "█▄▄▀ "],
    'C': [" ▄▀▀▄", "█    ", "█    ", " ▀▄▄▀"],
    'D': ["█▀▀▄ ", "█  █ ", "█  █ ", "█▄▄▀ "],
    'E': ["█▀▀▀", "█▀▀ ", "█   ", "█▄▄▄"],
    'F': ["█▀▀▀", "█▀▀ ", "█   ", "█   "],
    'G': [" ▄▀▀▄", "█  ▄▄", "█   █", " ▀▄▄▀"],
    'H': ["█  █", "█▄▄█", "█  █", "█  █"],
    'I': ["█", "█", "█", "█"],
    'J': ["  ▄█", "  ██", "█ ██", "▀▄██"],
    'K': ["█  ▄▀", "██▀  ", "█ █▄ ", "█   █"],
    'L': ["█   ", "█   ", "█   ", "██▄▄"],
    'M': ["██ ██", "█ █ █", "█   █", "█   █"],
    'N': ["█▀▄ █", "█ █ █", "█ █ █", "█ ▀▄█"],
    'O': [" ▄▀▀▄ ", "█    █", "█    █", " ▀▄▄▀ "],
    'P': ["█▀▀▄ ", "█▄▄▀ ", "█    ", "█    "],
    'Q': [" ▄▀▀▄ ", "█    █", "█  █ █", " ▀▄▄▀▀"],
    'R': ["█▀▀▄ ", "█▄▄▀ ", "█  █ ", "█   █"],
    'S': [" ▄▀▀▀", " ▀▀▄ ", "    █", "▀▄▄▄▀"],
    'T': ["▀██▀", "  █  ", "  █  ", "  █  "],
    'U': ["█  █", "█  █", "█  █", " ▀▀ "],
    'V': ["█    █", "█    █", " █  █ ", "  ██  "],
    'W': ["█   █", "█ █ █", "██ ██", "█   █"],
    'X': ["█  █", " ██ ", " ██ ", "█  █"],
    'Y': ["█  █", " ▀█▀", "  █ ", "  █ "],
    'Z': ["▀▀▀█", "  ▄▀", " ▄▀ ", "██▄▄"],
    ' ': ["    ", "    ", "    ", "    "],
    '0': [" ▄▀▀▄ ", "█  █ █", "█ █  █", " ▀▄▄▀ "],
    '1': [" ▄█ ", "  █ ", "  █ ", " ▄█▄"],
    '2': [" ▄▀▀▄", "   ▄▀", " ▄▀  ", "██▄▄"],
    '3': ["▀▀▀▄", " ▀▀▄", "    █", "▄▄▄▀"],
    '4': ["█  █", "█▄▄█", "   █", "   █"],
    '5': ["████", "█▄▄ ", "   █", "▄▄▄▀"],
    '6': [" ▄▀▀▄", "█▄▄  ", "█  █ ", " ▀▄▄▀"],
    '7': ["████", "   █", "  █ ", " █  "],
    '8': [" ▄▀▀▄ ", " ▀▄▄▀ ", " ▄▀▀▄ ", " ▀▄▄▀ "],
    '9': [" ▄▀▀▄ ", "▀▄▄██ ", "   █  ", " ▄▀   "],
    '!': ["█", "█", " ", "▄"],
    '?': ["▄▀▀▄", "  ▄▀", " █  ", " ▄  "],
    '-': ["    ", "▀▀▀▀", "    ", "    "],
    '+': [" ▄ ", "███", " █ ", "   "],
    '=': ["▀▀▀", "   ", "▀▀▀", "   "],
}

@app.command()
def ascii(text: str = typer.Argument(..., help="Text to convert to ASCII banner")):
    """Generate a clean ASCII banner from input text."""
    lines = ["", "", "", ""]
    for char in text.upper():
        char_lines = ASCII_FONT.get(char, ASCII_FONT.get('?', [" ? ", " ? ", "   ", " ? "]))
        for i in range(4):
            lines[i] += char_lines[i] + "  "
            
    banner = "\n".join(lines)
    console.print(f"\n[accent]{banner}[/accent]\n")
    add_xp("generated_ascii", 5)

@app.command()
def quiz(topic: str = typer.Option("programming", "--topic", "-t", help="Quiz topic")):
    """Take an AI-generated trivia quiz on your chosen topic."""
    prompt = (
        f"Generate a single multiple-choice trivia question about '{topic}'. "
        "Format the output strictly as a JSON object with these keys:\n"
        '- "question": "the question string"\n'
        '- "options": {"A": "option A", "B": "option B", "C": "option C", "D": "option D"}\n'
        '- "correct_answer": "A", "B", "C", or "D"\n'
        '- "explanation": "brief fun explanation of the answer"\n'
        "Do not include any Markdown tags or code block backticks around the JSON."
    )
    
    with console.status("[accent]Generating a tricky question...[/accent]"):
        response = query_ai(prompt)
        
    try:
        # Clean up in case LLM added markdown backticks
        clean_resp = re.sub(r"^```json|```$", "", response.strip(), flags=re.IGNORECASE).strip()
        data = json.loads(clean_resp)
        
        console.print(Panel(f"[bold]{data['question']}[/bold]", title="🧠 Harshal Trivia Challenge", border_style="magenta"))
        
        for opt, val in data["options"].items():
            console.print(f"  [bold cyan]{opt}[/bold cyan]: {val}")
            
        console.print("")
        user_choice = typer.prompt("Your answer (A, B, C, or D)").strip().upper()
        
        if user_choice == data["correct_answer"]:
            console.print("\n[success]🎉 Correct! You're a genius! 🎉[/success]")
            console.print(f"[dim]{data['explanation']}[/dim]")
            xp_res = add_xp("won_quiz", 25)
            console.print(f"[success]+25 XP[/success]")
        else:
            console.print(f"\n[danger]✗ Incorrect! The correct answer was {data['correct_answer']}.[/danger]")
            console.print(f"[dim]{data['explanation']}[/dim]")
            xp_res = add_xp("lost_quiz", 5)
            console.print(f"[info]+5 XP for participating![/info]")
            
    except Exception as e:
        console.print(f"[danger]Failed to parse quiz: {e}. Raw response: {response}[/danger]")

@app.command()
def story(
    topic: str = typer.Option("git conflict", "--topic", "-t", help="Theme/topic of the story"),
    genre: str = typer.Option("comedy", "--genre", "-g", help="Genre of the story")
):
    """Generate a short coding story using AI."""
    prompt = f"Write a short, engaging story (about 2 paragraphs) in the {genre} genre about: '{topic}'. Make it relatable to developers."
    
    with console.status("[accent]Weaving a tale...[/accent]"):
        story_text = query_ai(prompt)
        
    console.print(Panel(story_text, title=f"📖 A Short Story about {topic.capitalize()}", border_style="blue", expand=False))
    add_xp("generated_story", 10)

@app.command()
def roast(
    file_path: str = typer.Argument(..., help="Path to code file to roast")
):
    """Sarcastic, humorous AI roast of your code (requires consent!)."""
    if not os.path.exists(file_path):
        console.print(f"[danger]Error: File not found at '{file_path}'[/danger]")
        raise typer.Exit(1)
        
    console.print("[warning]WARNING: You are requesting an AI roast of your precious code. It may hurt your feelings.[/warning]")
    consent = typer.confirm("Do you give consent to be roasted mercilessly?")
    if not consent:
        console.print("[info]Smart choice. Safe travels, developer.[/info]")
        return
        
    try:
        with open(file_path, "r", encoding="utf-8", errors="replace") as f:
            code = f.read(6000)  # Read up to 6k characters
    except Exception as e:
        console.print(f"[danger]Error reading file: {e}[/danger]")
        raise typer.Exit(1)
        
    prompt = (
        "You are a savage, witty senior developer roasting code. Roast the following code snippet. "
        "Be sarcastic, mock the variable names, comments (or lack thereof), potential bugs, and general code choices. "
        "Be funny but not abusive. Code:\n" + code
    )
    
    with console.status("[accent]Analyzing your terrible code...[/accent]"):
        roast_text = query_ai(prompt)
        
    console.print(Panel(roast_text, title=f"🔥 Roast of {os.path.basename(file_path)}", border_style="red", expand=False))
    add_xp("got_roasted", 15)

def render_image_to_ansi(url: str, max_width: int = 50) -> str:
    """Download an image from a URL and render it to a high-resolution ANSI string using half-blocks."""
    import io
    try:
        from PIL import Image
    except ImportError:
        return ""
        
    try:
        # Download image bytes
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=10) as resp:
            img_bytes = resp.read()
            
        # Load image
        img = Image.open(io.BytesIO(img_bytes))
        img = img.convert('RGB')
        
        # Calculate aspect-ratio-corrected dimensions
        w, h = img.size
        width = max_width
        height = int(2.0 * width * h / w)
        
        # Keep dimensions within reasonable bounds
        width = max(1, width)
        height = max(2, height)
        if height % 2 != 0:
            height += 1
            
        img = img.resize((width, height), Image.Resampling.BILINEAR)
        
        lines = []
        for y in range(0, height, 2):
            line_parts = []
            for x in range(width):
                r1, g1, b1 = img.getpixel((x, y))
                r2, g2, b2 = img.getpixel((x, y + 1))
                # 38;2;r;g;b is foreground (bottom pixel), 48;2;r;g;b is background (top pixel)
                line_parts.append(f"\033[38;2;{r2};{g2};{b2};48;2;{r1};{g1};{b1}m▄\033[0m")
            lines.append("".join(line_parts))
            
        return "\n".join(lines)
    except Exception as e:
        return f"[dim]Failed to render image: {e}[/dim]"

@app.command()
def meme():
    """Fetch a random coding meme from Reddit or display a terminal meme."""
    # Reddit programmerhumor JSON API wrapper
    url = "https://meme-api.com/gimme/programmerhumor"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    
    try:
        with console.status("[accent]Hunting for quality memes...[/accent]"):
            with urllib.request.urlopen(req, timeout=5) as response:
                data = json.loads(response.read().decode("utf-8"))
                
        title = data.get("title", "Coding Meme")
        img_url = data.get("url", "")
        post_link = data.get("postLink", "")
        
        # Try to render image to ANSI
        rendered_image = ""
        has_pillow = False
        try:
            from PIL import Image
            has_pillow = True
        except ImportError:
            pass
            
        if has_pillow and img_url:
            with console.status("[accent]Rendering image to terminal...[/accent]"):
                rendered_image = render_image_to_ansi(img_url)
                
        if rendered_image:
            console.print(f"\n[bold cyan]👾 {title}[/bold cyan]\n")
            console.print(rendered_image)
            console.print(f"\n[dim]Reddit Post: {post_link} | Image: {img_url}[/dim]\n")
        else:
            tip = "" if has_pillow else "\n\n[dim]Tip: Run 'pip install pillow' to render images directly in your terminal![/dim]"
            console.print(Panel(
                f"[bold cyan]{title}[/bold cyan]\n\n[underline]{img_url}[/underline]\n\n[dim]Reddit Post: {post_link}[/dim]{tip}",
                title="👾 Coding Meme",
                border_style="cyan",
                expand=False
            ))
        add_xp("fetched_meme", 10)
    except Exception:
        # Offline/error fallback joke list
        jokes = [
            "There are 10 types of people in the world: those who understand binary, and those who don't.",
            "How many programmers does it take to change a light bulb?\nNone, that's a hardware problem.",
            "['hip', 'hip']\n(hip hip array!)",
            "Why do programmers wear glasses?\nBecause they can't C#.",
            "A SQL query walks into a bar, walks up to two tables and asks, 'Can I join you?'"
        ]
        chosen = random.choice(jokes)
        console.print(Panel(
            f"[warning]Meme API offline, so here is a classic programmer joke instead:[/warning]\n\n[bold]{chosen}[/bold]",
            title="👾 Text-based Meme",
            border_style="yellow",
            expand=False
        ))
        add_xp("read_fallback_joke", 5)
