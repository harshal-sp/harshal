import typer
import random
import json
from pathlib import Path
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from harshal.core.config import ConfigManager
from harshal.core.database import query_db
from harshal.core.xp import update_streak, get_total_xp, get_level_from_xp
from harshal.core.tools import get_weather
from harshal.core.ai_engine import AIEngine

app = typer.Typer(help="Start your day with a morning briefing")
console = Console()

def get_random_quote() -> dict:
    """Load a random quote from quotes.json."""
    quotes_path = Path(__file__).parent.parent / "data" / "quotes.json"
    if quotes_path.exists():
        try:
            with open(quotes_path, "r", encoding="utf-8") as f:
                quotes = json.load(f)
                if quotes:
                    return random.choice(quotes)
        except Exception:
            pass
    return {
        "quote": "The only way to do great work is to love what you do.",
        "author": "Steve Jobs"
    }

def get_ai_weather_commentary(city: str, weather_str: str, name: str, theme: str) -> str:
    """Query AI to generate a quick, theme-aligned weather commentary."""
    config_manager = ConfigManager()
    ai_engine = AIEngine(config_manager)
    
    query = (
        f"The user {name} is checking their morning dashboard in {city}.\n"
        f"Current weather: '{weather_str}'.\n"
        f"Write a very brief, witty, 1-sentence comment about this weather matching the theme '{theme}'. "
        f"Keep it under 20 words, without formatting or markdown."
    )
    
    try:
        litellm_lib = ai_engine._get_litellm()
        params = ai_engine.resolve_llm_params()
        system_prompt = ai_engine.get_system_prompt()
        
        response = litellm_lib.completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": query}
            ],
            stream=False,
            **params
        )
        if response.choices and response.choices[0].message.content:
            return response.choices[0].message.content.strip().strip('"')
    except Exception:
        pass
    
    return f"Have a splendid day in {city}!"

def get_ai_focus_suggestion(todos: list, weather_str: str, theme: str) -> str:
    """Query AI to generate a single key focus point for the day."""
    config_manager = ConfigManager()
    ai_engine = AIEngine(config_manager)
    
    todos_str = ", ".join([row["task"] for row in todos]) if todos else "No active tasks"
    query = (
        f"The user has these pending tasks: '{todos_str}'.\n"
        f"Weather is: '{weather_str}'.\n"
        f"Suggest one single focus point or motivational tip for today (under 20 words). "
        f"Align it with the personality theme '{theme}'. Do not use markdown."
    )
    
    try:
        litellm_lib = ai_engine._get_litellm()
        params = ai_engine.resolve_llm_params()
        system_prompt = ai_engine.get_system_prompt()
        
        response = litellm_lib.completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": query}
            ],
            stream=False,
            **params
        )
        if response.choices and response.choices[0].message.content:
            return response.choices[0].message.content.strip().strip('"')
    except Exception:
        pass
        
    return "Prioritize your highest value task and protect your focus time."

@app.command("morning")
def morning():
    """
    Generate your personal daily briefing dashboard.
    """
    config_manager = ConfigManager()
    name = config_manager.get("user.name", "User")
    city = config_manager.get("user.city", "Bengaluru")
    theme = config_manager.get("user.theme", "cheerful & witty")
    
    # 1. Update/check streak
    streak, was_updated = update_streak()
    total_xp = get_total_xp()
    level, xp_in_level, xp_needed = get_level_from_xp(total_xp)
    
    # 2. Get Weather
    weather_info = get_weather(city)
    weather_commentary = get_ai_weather_commentary(city, weather_info, name, theme)
    
    # 3. Get Top 3 Todos
    todos = query_db(
        "SELECT id, task, priority, due_date FROM todos WHERE is_done = 0 "
        "ORDER BY case priority when 'high' then 1 when 'medium' then 2 when 'low' then 3 else 4 end ASC, "
        "created_at DESC LIMIT 3"
    )
    
    # 4. Get Quote
    quote_data = get_random_quote()
    
    # 5. Get AI suggested focus
    focus_suggestion = get_ai_focus_suggestion(todos, weather_info, theme)
    
    # RENDER THE DASHBOARD
    console.print(f"[bold magenta]🌅 HARSHAL MORNING BRIEFING[/bold magenta]")
    if was_updated:
        console.print(f"[bold yellow]🔥 Streak Check-in! Daily streak updated to {streak} days! +{streak * 25} XP awarded.[/bold yellow]\n")
    else:
        console.print(f"[dim]Daily streak: {streak} days (Already checked-in today)[/dim]\n")
        
    # Grid Construction
    grid = Table.grid(expand=True, padding=1)
    grid.add_column(ratio=1)
    grid.add_column(ratio=1)
    
    # Panel 1: Greeting & Level Profile
    profile_text = (
        f"[bold text]Good morning, {name}![/bold text]\n\n"
        f"⭐ [bold]Level {level}[/bold] [dim]({xp_in_level}/{xp_needed} XP)[/dim]\n"
        f"🔥 [bold]{streak}-Day Streak[/bold]"
    )
    p1 = Panel(profile_text, title="👤 Profile", border_style="cyan")
    
    # Panel 2: Weather info
    weather_text = (
        f"[bold]{weather_info}[/bold]\n\n"
        f"[italic]{weather_commentary}[/italic]"
    )
    p2 = Panel(weather_text, title=f"🌤️ Weather: {city}", border_style="yellow")
    
    # Panel 3: Top 3 Todos
    if todos:
        todo_lines = []
        prio_colors = {"high": "red", "medium": "yellow", "low": "green"}
        for t in todos:
            color = prio_colors.get(t["priority"], "white")
            prio_tag = f"[{color}]{t['priority'].upper()}[/{color}]"
            todo_lines.append(f"- [{t['id']}] {t['task']} ({prio_tag})")
        todo_text = "\n".join(todo_lines)
    else:
        todo_text = "[green]✓ All caught up! No pending tasks.[/green]"
    p3 = Panel(todo_text, title="🎯 Top Focus Tasks", border_style="red")
    
    # Panel 4: Random quote
    quote_text = f"\"{quote_data['quote']}\"\n\n[dim]— {quote_data['author']}[/dim]"
    p4 = Panel(quote_text, title="💭 Inspiring Words", border_style="green")
    
    # Add rows to grid
    grid.add_row(p1, p2)
    grid.add_row(p3, p4)
    
    # Panel 5: AI Suggested Focus (Full Width)
    p5 = Panel(focus_suggestion, title="💡 Harshal's Focus Tip for Today", border_style="magenta", expand=True)
    
    console.print(grid)
    console.print(p5)
