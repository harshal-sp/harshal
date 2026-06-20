import datetime
import typer
from rich.panel import Panel
from rich.table import Table
from harshal.core.console import console
from harshal.core.database import get_stats, get_xp_for_level
from harshal.core.ai import query_ai

app = typer.Typer(help="Gamification, levels, and user statistics")

def get_xp_bar(xp: int, xp_needed: int, width: int = 30) -> str:
    """Generate a custom XP progress bar."""
    filled_width = int(round((xp / xp_needed) * width))
    empty_width = width - filled_width
    bar = "█" * filled_width + "░" * empty_width
    percent = (xp / xp_needed) * 100
    return f"[green]{bar}[/green] {xp}/{xp_needed} XP ({percent:.1f}%)"

@app.command()
def level():
    """Show your current level, XP progress, and level title."""
    stats = get_stats()
    lvl = stats["level"]
    xp = stats["xp"]
    xp_needed = stats["xp_needed"]
    
    # Generate a humorous developer title based on level
    titles = {
        1: "Hello World Compiler",
        2: "StackOverflow Copy-Paster",
        3: "Semicolon Locator",
        4: "Merge Conflict Resolver",
        5: "Git Force-Pusher",
        6: "Docker Containerizer",
        7: "Legacy Code Refactorer",
        8: "Production Server Breaker",
        9: "Kubernetes Orchestrator",
        10: "Root User / CLI Legend"
    }
    
    title = titles.get(lvl, "Elite Hackerman" if lvl > 10 else titles[1])
    
    content = f"[bold yellow]Level {lvl}[/bold yellow] - [cyan]{title}[/cyan]\n\n"
    content += get_xp_bar(xp, xp_needed)
    
    # Let AI comment on their level progress
    prompt = f"The user is at Level {lvl} with title '{title}'. Write a very short, funny encouraging/sarcastic 1-sentence comment."
    with console.status("[accent]Consulting the rank master...[/accent]"):
        ai_comment = query_ai(prompt)
        
    content += f"\n\n[italic dim]\"{ai_comment}\"[/italic dim]"
    
    console.print(Panel(content, title="🛡️ Harshal Hero Level", border_style="yellow", expand=False))

@app.command()
def stats():
    """Display active streaks, action stats, and a 30-day activity heatmap."""
    stats_data = get_stats()
    streak = stats_data["streak"]
    total = stats_data["total_actions"]
    heatmap = stats_data["heatmap"]
    
    # Display general stats
    console.print(f"\n🔥 [bold red]Daily Streak:[/bold red] {streak} day(s)")
    console.print(f"📊 [bold cyan]Total Logged Actions:[/bold cyan] {total}\n")
    
    # Build Heatmap
    # We want to render a 30-day grid representing Sunday through Saturday
    # Let's find dates for the last 35 days (5 full weeks) to make a nice rectangular grid
    today = datetime.date.today()
    # Go back to the Sunday of the week that started 30 days ago
    start_date = today - datetime.timedelta(days=34)
    # Align start_date to the nearest previous Sunday
    start_day_of_week = start_date.weekday()  # Monday = 0, Sunday = 6
    if start_day_of_week != 6:  # If not Sunday
        start_date = start_date - datetime.timedelta(days=(start_day_of_week + 1) % 7)
        
    # Generate dates from start_date to today
    dates = []
    curr = start_date
    while curr <= today:
        dates.append(curr)
        curr += datetime.timedelta(days=1)
        
    # Pad to complete the last week (up to Saturday)
    end_day_of_week = today.weekday()
    if end_day_of_week != 5:  # If not Saturday
        pad_days = (5 - end_day_of_week) % 7
        for i in range(1, pad_days + 1):
            dates.append(today + datetime.timedelta(days=i))
            
    # Map dates into rows of weeks (each week has 7 days, Sunday to Saturday)
    weeks = []
    current_week = []
    for d in dates:
        current_week.append(d)
        if len(current_week) == 7:
            weeks.append(current_week)
            current_week = []
            
    # Now draw the grid
    # Grid characters:
    # ░ = 0 actions
    # ▒ = 1-2 actions
    # ▓ = 3-5 actions
    # █ = 6+ actions
    
    grid_rows = []
    # Weekday labels: S M T W T F S
    grid_rows.append("     S  M  T  W  T  F  S")
    
    for i, week in enumerate(weeks):
        row_str = f"Wk {i+1} "
        for d in week:
            # If the date is in the future relative to today, show empty space
            if d > today:
                row_str += "   "
                continue
                
            date_str = d.isoformat()
            act_info = heatmap.get(date_str, {"count": 0, "xp": 0})
            count = act_info["count"]
            
            if count == 0:
                block = "[grey37]░[/grey37]"
            elif count <= 2:
                block = "[green4]▒[/green4]"
            elif count <= 5:
                block = "[green3]▓[/green3]"
            else:
                block = "[bright_green]█[/bright_green]"
                
            # If it is today's date, highlight it
            if d == today:
                row_str += f"({block})"
            else:
                row_str += f" {block} "
                
        grid_rows.append(row_str)
        
    heatmap_panel = Panel(
        "\n".join(grid_rows) + "\n\nLegend:  ░ 0  ▒ 1-2  ▓ 3-5  █ 6+\n( ) indicates today",
        title="📅 30-Day Contribution Heatmap",
        border_style="green",
        expand=False
    )
    
    console.print(heatmap_panel)
