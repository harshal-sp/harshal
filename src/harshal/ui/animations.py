import sys
import time
import random
from contextlib import contextmanager
from rich.live import Live
from rich.text import Text
from harshal.ui.console import console, current_theme_name

def play_confetti_animation(duration: float = 1.5, speed: float = 0.05):
    """
    Renders a live particle-based confetti burst on the terminal screen.
    """
    emojis = ["🎉", "✨", "🌟", "🍬", "🌈", "💖", "🎨", "🎈", "🥳"]
    width = 50
    height = 12
    
    particles = []
    # Generate particles shooting upwards from bottom center
    for _ in range(35):
        particles.append({
            "x": width / 2.0,
            "y": height - 1.0,
            "vx": random.uniform(-2.5, 2.5),
            "vy": random.uniform(-4.5, -1.5),
            "char": random.choice(emojis)
        })
        
    start_time = time.time()
    
    with Live(auto_refresh=False, screen=False, console=console) as live:
        while time.time() - start_time < duration:
            grid = [["  " for _ in range(width)] for _ in range(height)]
            
            for p in particles:
                p["x"] += p["vx"]
                p["y"] += p["vy"]
                p["vy"] += 0.40  # Gravity simulation
                p["vx"] *= 0.96  # Friction
                
                ix = int(p["x"])
                iy = int(p["y"])
                
                if 0 <= ix < width and 0 <= iy < height:
                    grid[iy][ix] = p["char"]
                    
            lines = ["".join(row) for row in grid]
            live.update(Text("\n".join(lines)), refresh=True)
            time.sleep(speed)
            
    console.print()

def stream_rich_text(text: str, delay: float = 0.02):
    """
    Streams text to the console, character by character, parsing Rich markup tags
    on the fly to maintain styling without exposing raw brackets.
    """
    in_tag = False
    tag_buffer = ""
    for char in text:
        if char == "[":
            in_tag = True
            tag_buffer = "["
            continue
        elif in_tag:
            tag_buffer += char
            if char == "]":
                in_tag = False
                console.print(tag_buffer, end="", highlight=False)
                tag_buffer = ""
            continue
        else:
            console.print(char, end="", highlight=False)
            sys.stdout.flush()
            time.sleep(delay)
    console.print()

@contextmanager
def show_spinner(message: str = "Loading..."):
    """
    Displays a theme-specific Rich spinner status.
    """
    spinners = {
        "fun": "aesthetic",
        "serious": "dots",
        "cyber": "pipe",
        "cute": "hearts"
    }
    
    selected_spinner = spinners.get(current_theme_name, "dots")
    with console.status(message, spinner=selected_spinner) as status:
        yield status

def run_spinner_progress(duration: float = 2.0, message: str = "Processing..."):
    """
    Runs a themed spinner animation for a fixed duration.
    """
    with show_spinner(message):
        time.sleep(duration)
