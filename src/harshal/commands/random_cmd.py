import random
import secrets
import string
import time
import typer
from rich.panel import Panel
from rich.live import Live
from rich.style import Style
from harshal.core.console import console
from harshal.core.ai import query_ai
from harshal.core.database import add_xp

from typer.core import TyperGroup

class RandomGroup(TyperGroup):
    def parse_args(self, ctx, args):
        if not args:
            args = ['string', '10']
        elif args[0].isdigit():
            args = ['string', args[0]] + args[1:]
        elif args[0] not in self.list_commands(ctx) and not args[0].startswith('-'):
            pass
        return super().parse_args(ctx, args)

app = typer.Typer(cls=RandomGroup, help="Randomness, secure password/UUID generators, and fun tools.")

@app.command()
def password(
    length: int = typer.Option(16, "--length", "-l", help="Length of the password"),
    no_digits: bool = typer.Option(False, "--no-digits", help="Exclude numbers"),
    no_symbols: bool = typer.Option(False, "--no-symbols", help="Exclude symbols"),
):
    """Generate a secure, cryptographically random password."""
    chars = string.ascii_letters
    if not no_digits:
        chars += string.digits
    if not no_symbols:
        chars += "!@#$%^&*()_+-=[]{}|;:,.<>?"
        
    pwd = "".join(secrets.choice(chars) for _ in range(length))
    console.print(Panel(f"[highlight]{pwd}[/highlight]", title="Secure Password", expand=False))
    
    xp_res = add_xp("generated_password", 5)
    console.print(f"[success]+5 XP[/success]")

@app.command()
def number(
    min_val: int = typer.Argument(1, help="Minimum range"),
    max_val: int = typer.Argument(100, help="Maximum range"),
):
    """Generate a random number in a given range."""
    if min_val >= max_val:
        console.print("[danger]Error: Minimum must be less than maximum.[/danger]")
        raise typer.Exit(1)
        
    num = random.randint(min_val, max_val)
    console.print(f"🎲 Random number between {min_val} and {max_val}: [bold yellow]{num}[/bold yellow]")
    
    xp_res = add_xp("generated_number", 5)

@app.command()
def choice(
    options: list[str] = typer.Argument(..., help="Items to choose from (e.g. choice option1 option2)")
):
    """Choose a random item from a list with suspense."""
    if not options:
        console.print("[danger]Error: Provide at least one option.[/danger]")
        raise typer.Exit(1)
        
    console.print("[accent]Analyzing choices...[/accent]")
    suspense_steps = [
        "🎲 Rolling the dice...",
        "🔮 Consulting the digital oracle...",
        "🥁 Drumroll, please...",
    ]
    
    for step in suspense_steps:
        console.print(f"  {step}")
        time.sleep(0.6)
        
    chosen = random.choice(options)
    console.print(f"\n✨ The winner is: [bold yellow blink]{chosen}[/bold yellow blink]! ✨\n")
    
    xp_res = add_xp("made_choice", 5)

@app.command()
def meal(
    ingredients: str = typer.Option(None, "--ingredients", "-i", help="Comma-separated ingredients you have")
):
    """Generate a random chef-like recipe using AI."""
    with console.status("[accent]Cooking up a recipe idea...[/accent]"):
        if ingredients:
            prompt = f"Create a short, chaotic, and funny recipe using these ingredients: {ingredients}. Make it quick for a developer."
        else:
            prompt = "Generate a random, creative, quick developer-themed recipe idea. Make it funny, name it something techy."
        recipe = query_ai(prompt)
        
    console.print(Panel(recipe, title="🍳 AI Recipe Generator", border_style="green", expand=False))
    xp_res = add_xp("meal_idea", 10)

@app.command()
def color(
    hex_code: str = typer.Option(None, "--hex", "-h", help="Custom hex color (e.g. #ff00ff)"),
):
    """Generate and preview a random or custom color block in the terminal."""
    if hex_code:
        # Validate hex code
        clean_hex = hex_code.lstrip("#")
        if len(clean_hex) != 6 or not all(c in string.hexdigits for c in clean_hex):
            console.print("[danger]Error: Invalid hex color format. E.g. #FF5733[/danger]")
            raise typer.Exit(1)
    else:
        # Generate random color
        clean_hex = f"{random.randint(0, 255):02x}{random.randint(0, 255):02x}{random.randint(0, 255):02x}"
        
    # Convert hex to RGB
    r = int(clean_hex[0:2], 16)
    g = int(clean_hex[2:4], 16)
    b = int(clean_hex[4:6], 16)
    
    # We display a block of color. Typer/Rich can display ANSI/TrueColor styling.
    # Create style using the hex color
    color_style = Style(bgcolor=f"rgb({r},{g},{b})")
    
    # Create the block of color
    color_block = "\n".join(" " * 40 for _ in range(5))
    
    console.print(f"Color: [bold]#{clean_hex.upper()}[/bold] (RGB: {r}, {g}, {b})")
    console.print(color_block, style=color_style)
    console.print("")
    
    add_xp("color_preview", 5)

@app.command()
def uuid(
    count: int = typer.Option(1, "--count", "-c", help="Number of UUIDs to generate"),
    uppercase: bool = typer.Option(False, "--uppercase", "-u", help="Output uppercase letters"),
):
    """Generate cryptographically secure v4 UUIDs."""
    import uuid as _uuid
    for _ in range(count):
        val = str(_uuid.uuid4())
        if uppercase:
            val = val.upper()
        console.print(val)
    add_xp("generate_uuid", 5 * count)

@app.command()
def excuse(
    scenario: str = typer.Option(None, "--scenario", "-s", help="The specific context for your excuse (e.g. 'late code', 'bug in prod')"),
):
    """Get a random developer excuse (locally or AI-generated for a scenario)."""
    excuses = [
        "It worked on my machine.",
        "That's a feature, not a bug.",
        "The third-party API is experiencing intermittent latency.",
        "I was told to focus on speed over perfection.",
        "It's a caching issue, try clearing your browser storage.",
        "Who merged that branch into main without running tests?",
        "Our staging environment doesn't match production.",
        "It's a DNS propagation delay, just give it 24 hours.",
        "The compiler optimization must have optimized out the logic.",
        "I was refactoring some legacy code and it triggered a side effect.",
        "Someone must have changed the environment variables.",
    ]
    if scenario:
        with console.status(f"[accent]Consulting AI for excuse for: {scenario}...[/accent]"):
            prompt = f"Generate a funny, creative, and highly realistic developer excuse for this scenario: '{scenario}'. Keep it brief (1-2 sentences)."
            excuse_text = query_ai(prompt)
    else:
        excuse_text = random.choice(excuses)
        
    console.print(Panel(f"[highlight]{excuse_text}[/highlight]", title="Developer Excuse", expand=False))
    add_xp("developer_excuse", 5)

@app.command()
def lorem(
    paragraphs: int = typer.Option(1, "--paragraphs", "-p", help="Number of paragraphs to generate"),
    sentences: int = typer.Option(None, "--sentences", "-s", help="Number of sentences (ignores paragraphs count if set)"),
):
    """Generate dummy Lorem Ipsum text for testing and prototyping."""
    words = [
        "lorem", "ipsum", "dolor", "sit", "amet", "consectetur", "adipiscing", "elit", 
        "sed", "do", "eiusmod", "tempor", "incididunt", "ut", "labore", "et", "dolore", 
        "magna", "aliqua", "ut", "enim", "ad", "minim", "veniam", "quis", "nostrud", 
        "exercitation", "ullamco", "laboris", "nisi", "ut", "aliquip", "ex", "ea", 
        "commodo", "consequat", "duis", "aute", "irure", "dolor", "in", "reprehenderit", 
        "in", "voluptate", "velit", "esse", "cillum", "dolore", "eu", "fugiat", "nulla", 
        "pariatur", "excepteur", "sint", "occaecat", "cupidatat", "non", "proident", 
        "sunt", "in", "culpa", "qui", "officia", "deserunt", "mollit", "anim", "id", "est", "laborum"
    ]
    
    def generate_sentence():
        length = random.randint(6, 14)
        sent = [random.choice(words) for _ in range(length)]
        sent[0] = sent[0].capitalize()
        return " ".join(sent) + "."

    if sentences:
        text = " ".join(generate_sentence() for _ in range(sentences))
        console.print(text)
    else:
        paras = []
        for _ in range(paragraphs):
            sent_count = random.randint(3, 6)
            paras.append(" ".join(generate_sentence() for _ in range(sent_count)))
        console.print("\n\n".join(paras))
        
    add_xp("generate_lorem", 5)

@app.command("string", hidden=True)
def random_string(
    length: int = typer.Argument(10, help="Length of the random string")
):
    """Generate a random alphanumeric string of a given length."""
    import string as _string
    import secrets as _secrets
    
    if length <= 0 or length >= 1000:
        console.print("[warning]Length must be less than 1000. Using default of 10.[/warning]")
        length = 10
        
    chars = _string.ascii_letters + _string.digits
    rand_str = "".join(_secrets.choice(chars) for _ in range(length))
    console.print(rand_str)
    add_xp("random_callback_str", 5)
