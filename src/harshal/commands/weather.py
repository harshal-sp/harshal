import json
import urllib.request
import urllib.parse
import typer
from rich.panel import Panel
from rich.table import Table
from rich.columns import Columns
from harshal.core.console import console
from harshal.core.ai import query_ai
from harshal.core.database import add_xp

app = typer.Typer(help="Weather commands")

def fetch_weather(city: str = "") -> dict | None:
    """Fetch weather data from wttr.in in JSON format."""
    # If city is specified, URL-encode it
    city_path = urllib.parse.quote(city) if city else ""
    url = f"https://wttr.in/{city_path}?format=j1"
    
    headers = {"User-Agent": "curl/7.64.1"}  # wttr.in behaves better with curl user agent
    req = urllib.request.Request(url, headers=headers)
    
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            return json.loads(response.read().decode("utf-8"))
    except Exception:
        return None

@app.callback(invoke_without_command=True)
def weather(
    ctx: typer.Context,
    city: str = typer.Argument(None, help="City name to check weather for")
):
    """Fetch current weather and get AI commentary."""
    if ctx.invoked_subcommand is not None:
        return

    # Check database/config for default city if none provided
    from harshal.core.config import get_config_value
    if not city:
        city = get_config_value("wttr_default_city") or ""

    with console.status("[accent]Checking the clouds...[/accent]") as status:
        data = fetch_weather(city)
        
    if not data:
        console.print("[danger]Could not fetch weather data. Are you sure you are connected to the internet?[/danger]")
        raise typer.Exit(1)
        
    try:
        current = data["current_condition"][0]
        area = data["nearest_area"][0]
        
        temp_c = current["temp_C"]
        temp_f = current["temp_F"]
        desc = current["weatherDesc"][0]["value"]
        humidity = current["humidity"]
        wind = current["windspeedKmph"]
        city_resolved = area["areaName"][0]["value"]
        country = area["country"][0]["value"]
        
        # Build weather details table
        table = Table.grid(padding=(0, 2))
        table.add_row("[cyan]Temperature:[/cyan]", f"{temp_c}°C / {temp_f}°F")
        table.add_row("[cyan]Condition:[/cyan]", desc)
        table.add_row("[cyan]Humidity:[/cyan]", f"{humidity}%")
        table.add_row("[cyan]Wind Speed:[/cyan]", f"{wind} km/h")
        
        # Determine color/emoji based on temp and description
        emoji = "☀️"
        color = "yellow"
        desc_lower = desc.lower()
        if "rain" in desc_lower or "shower" in desc_lower or "drizzle" in desc_lower:
            emoji = "🌧️"
            color = "blue"
        elif "cloud" in desc_lower or "overcast" in desc_lower:
            emoji = "☁️"
            color = "white"
        elif "snow" in desc_lower or "sleet" in desc_lower or "ice" in desc_lower:
            emoji = "❄️"
            color = "cyan"
        elif "thunder" in desc_lower or "storm" in desc_lower:
            emoji = "⛈️"
            color = "magenta"
            
        card_content = Table.grid()
        card_content.add_row(f"[bold {color}]{emoji} Weather in {city_resolved}, {country}[/bold {color}]")
        card_content.add_row("")
        card_content.add_row(table)
        
        # Ask AI for funny commentary
        ai_prompt = (
            f"Write a funny, short developer commentary (1-2 sentences) about the weather in {city_resolved}. "
            f"Current temperature is {temp_c}C, condition is '{desc}'. Mention coding, debugging, or staying inside."
        )
        ai_comment = query_ai(ai_prompt)
        
        card_content.add_row("")
        card_content.add_row(f"[italic dim]\"{ai_comment}\"[/italic dim]")
        
        # Display the card
        console.print(Panel(card_content, border_style=color, expand=False))
        
        # Award XP
        xp_res = add_xp("checked_weather", 10)
        console.print(f"[success]+10 XP[/success] (Level {xp_res['new_level']} | {xp_res['xp']}/{xp_res['xp_needed']} XP)")
        if xp_res['leveled_up']:
            console.print(f"[highlight]🎉 LEVEL UP! You reached level {xp_res['new_level']}! 🎉[/highlight]")
            
    except Exception as e:
        console.print(f"[danger]Error parsing weather data: {e}[/danger]")
        raise typer.Exit(1)
