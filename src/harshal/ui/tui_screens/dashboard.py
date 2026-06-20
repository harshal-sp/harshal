from textual.app import ComposeResult
from textual.containers import ScrollableContainer, Horizontal, Vertical
from textual.widgets import Static, ProgressBar, Label, Button
from rich.panel import Panel
from rich.text import Text
from rich.align import Align
from rich.box import ROUNDED
import datetime

from harshal.core.xp import get_total_xp, get_level_from_xp, get_streak_info
from harshal.core.database import query_db
from harshal.core.config import ConfigManager

class DashboardScreen(ScrollableContainer):
    """The home dashboard of Harshal TUI."""

    def compose(self) -> ComposeResult:
        yield Label("🌅 HARSHAL PRODUCTIVITY DASHBOARD", id="dashboard-title")
        
        # User Progress Block
        yield Vertical(
            Label("👑 Level & XP Progress", classes="section-header"),
            Static(id="xp-info-panel"),
            ProgressBar(id="xp-progress-bar", show_percentage=True, show_eta=False),
            id="xp-card",
            classes="card"
        )
        
        with Horizontal(id="middle-cards"):
            # Morning briefing & Focus
            yield Vertical(
                Label("💡 Today's Focus & Quote", classes="section-header"),
                Static(id="quote-panel"),
                Static(id="weather-panel"),
                id="focus-card",
                classes="card"
            )
            
            # Tasks Panel
            yield Vertical(
                Label("📋 Top Pending Tasks", classes="section-header"),
                Static(id="tasks-panel"),
                Horizontal(
                    Button("Add Task", id="dash-add-task-btn", variant="primary"),
                    Button("View All Tasks", id="dash-view-tasks-btn", variant="success"),
                    classes="card-buttons"
                ),
                id="tasks-card",
                classes="card"
            )

    def on_mount(self) -> None:
        self.refresh_dashboard_data()
        # Refresh every 10 seconds to keep stats and tasks updated
        self.set_interval(10.0, self.refresh_dashboard_data)

    def refresh_dashboard_data(self) -> None:
        """Fetches fresh data from database and updates widgets."""
        # 1. Level & XP
        total_xp = get_total_xp()
        level, xp_in_level, xp_needed_for_next = get_level_from_xp(total_xp)
        streak, last_date = get_streak_info()
        
        # Level info text
        next_threshold = xp_in_level + xp_needed_for_next
        xp_text = (
            f"[bold cyan]Level {level}[/bold cyan] • [dim]Total XP: {total_xp}[/dim]\n"
            f"[yellow]Streak: {streak} Days[/yellow] 🔥 [dim](Last active: {last_date or 'Never'})[/dim]"
        )
        self.query_one("#xp-info-panel", Static).update(xp_text)
        
        # Progress bar update
        pbar = self.query_one("#xp-progress-bar", ProgressBar)
        pbar.total = next_threshold if next_threshold > 0 else 100
        pbar.progress = xp_in_level
        
        # 2. Quote
        quote_text = '"Make today count!" — Harshal CLI'
        # Try loading custom quotes from database if possible
        try:
            quote_data = query_db("SELECT content FROM notes WHERE tags LIKE '%quote%' ORDER BY id DESC LIMIT 1", one=True)
            if quote_data:
                quote_text = quote_data["content"]
        except Exception:
            pass
        self.query_one("#quote-panel", Static).update(Align.left(f"[italic]{quote_text}[/italic]"))
        
        # 3. Weather
        config_manager = ConfigManager()
        city = config_manager.get("weather.city", "Unknown City")
        weather_str = f"🌤️ Weather for [bold accent]{city}[/bold accent]: Sunny, 22°C (Cached/Mocked)"
        try:
            weather_data = query_db("SELECT content FROM notes WHERE tags LIKE '%weather%' ORDER BY id DESC LIMIT 1", one=True)
            if weather_data:
                weather_str = f"🌤️ {weather_data['content']}"
        except Exception:
            pass
        self.query_one("#weather-panel", Static).update(weather_str)
        
        # 4. Tasks list
        tasks = query_db(
            "SELECT * FROM todos WHERE is_done = 0 ORDER BY CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END, id ASC LIMIT 4"
        )
        
        tasks_markup = []
        if tasks:
            for t in tasks:
                prio_color = {
                    "high": "red",
                    "medium": "yellow",
                    "low": "blue"
                }.get(t["priority"].lower(), "white")
                
                due_str = f" [dim](Due: {t['due_date']})[/dim]" if t["due_date"] else ""
                tasks_markup.append(
                    f"◽ [bold]{t['id']}[/bold] - {t['task']} "
                    f"[{prio_color}][{t['priority'].upper()}][/{prio_color}]{due_str}"
                )
            tasks_content = "\n".join(tasks_markup)
        else:
            tasks_content = "[dim]🎉 No pending tasks! Rest up or add some new ones.[/dim]"
            
        self.query_one("#tasks-panel", Static).update(tasks_content)
