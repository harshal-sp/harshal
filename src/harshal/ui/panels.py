from rich.panel import Panel
from rich.table import Table
from rich.box import ROUNDED

def render_tasks_panel(tasks: list[dict], title: str = "Task List") -> Panel:
    """
    Renders a list of tasks into a beautiful Rich Panel containing a structured table.
    """
    table = Table(show_header=True, header_style="primary", box=None, expand=True)
    table.add_column("ID", width=4, justify="right")
    table.add_column("Status", width=8, justify="center")
    table.add_column("Task", ratio=3)
    table.add_column("Priority", width=10, justify="center")
    
    for t in tasks:
        tid = str(t.get("id", ""))
        done = t.get("completed", False) or t.get("status", "").lower() == "completed"
        
        # Status icon
        chk = "✅" if done else "⬜"
        
        prio = t.get("priority", "medium").lower()
        prio_color = {
            "high": "bold red",
            "medium": "bold yellow",
            "low": "bold blue"
        }.get(prio, "bold white")
        
        prio_str = f"[{prio_color}]{prio.upper()}[/{prio_color}]"
        title_str = f"[muted]{t.get('title', '')}[/muted]" if done else t.get("title", "")
        
        table.add_row(tid, chk, title_str, prio_str)
        
    return Panel(table, title=f"[primary]{title}[/primary]", border_style="secondary", box=ROUNDED)


def render_morning_briefing(briefing_data: dict) -> Panel:
    """
    Renders a grid-based morning briefing dashboard including focus elements, reminders, and top tasks.
    """
    greeting = briefing_data.get("greeting", "Good morning!")
    quote = briefing_data.get("quote", "Make today count!")
    author = briefing_data.get("quote_author", "Unknown")
    
    weather_summary = briefing_data.get("weather", "Sunny, 22°C")
    tasks = briefing_data.get("tasks", [])
    reminders = briefing_data.get("reminders", [])
    
    col1_content = []
    col1_content.append(f"[primary]{greeting}[/primary]\n")
    col1_content.append(f"[italic]\"{quote}\"[/italic] — [accent]{author}[/accent]\n")
    col1_content.append(f"🌤️ [bold]Weather Update:[/bold]\n{weather_summary}")
    
    panel1 = Panel("\n".join(col1_content), title="[secondary]Today's Focus[/secondary]", border_style="accent", box=ROUNDED, expand=True)
    
    col2_content = []
    if reminders:
        col2_content.append("[bold]🔔 Reminders:[/bold]")
        for rem in reminders:
            col2_content.append(f" • {rem}")
        col2_content.append("")
    
    if tasks:
        col2_content.append("[bold]📋 Top Tasks:[/bold]")
        for t in tasks[:3]:
            done = t.get("completed", False) or t.get("status", "").lower() == "completed"
            chk = "✅" if done else "⬜"
            col2_content.append(f" {chk} {t.get('title', '')}")
    else:
        col2_content.append("[muted]No pending tasks for today![/muted]")
        
    panel2 = Panel("\n".join(col2_content), title="[secondary]Schedule & Tasks[/secondary]", border_style="secondary", box=ROUNDED, expand=True)
    
    # 2-column layout grid using Table.grid
    grid = Table.grid(expand=True)
    grid.add_column(ratio=1)
    grid.add_column(width=2) # Spacer column
    grid.add_column(ratio=1)
    
    grid.add_row(panel1, "", panel2)
    
    return Panel(grid, title="🌅 [primary]Morning Briefing[/primary]", border_style="primary", box=ROUNDED)


def render_weather_panel(weather_data: dict) -> Panel:
    """
    Renders a formatted weather summary card including conditions, stats, and next-day forecast.
    """
    city = weather_data.get("city", "Unknown City")
    temp = weather_data.get("temp", 20)
    cond = weather_data.get("condition", "Sunny").lower()
    humidity = weather_data.get("humidity", 50)
    wind = weather_data.get("wind", 10)
    
    emoji_map = {
        "sunny": "☀️",
        "clear": "☀️",
        "cloudy": "☁️",
        "partly cloudy": "⛅",
        "rainy": "🌧️",
        "rain": "🌧️",
        "shower": "🌦️",
        "thunderstorm": "⛈️",
        "storm": "⚡",
        "snowy": "❄️",
        "snow": "❄️",
        "mist": "🌫️",
        "fog": "🌫️",
        "windy": "💨"
    }
    
    icon = "🌡️"
    for k, v in emoji_map.items():
        if k in cond:
            icon = v
            break
            
    content = f"[bold accent]{icon} {cond.title()}[/bold accent]\n\n"
    content += f"[bold primary]Temperature:[/bold primary] {temp}°C\n"
    content += f"[bold primary]Humidity:[/bold primary] {humidity}%\n"
    content += f"[bold primary]Wind Speed:[/bold primary] {wind} km/h"
    
    forecasts = weather_data.get("forecast", [])
    if forecasts:
        content += "\n\n[bold secondary]Upcoming Forecast:[/bold secondary]\n"
        for f in forecasts[:3]:
            f_day = f.get("day", "Tomorrow")
            f_temp = f.get("temp", 20)
            f_cond = f.get("condition", "Sunny").lower()
            f_icon = "🌡️"
            for k, v in emoji_map.items():
                if k in f_cond:
                    f_icon = v
                    break
            content += f" • {f_day}: {f_icon} {f_temp}°C ({f_cond.title()})\n"
            
    return Panel(content.strip(), title=f"🌦️ [primary]Weather in {city}[/primary]", border_style="secondary", box=ROUNDED)


def render_system_health(health_data: dict) -> Panel:
    """
    Renders system statistics (CPU, memory, disk, battery) with visual progress bars.
    """
    cpu = health_data.get("cpu_pct", 0)
    mem = health_data.get("mem_pct", 0)
    disk = health_data.get("disk_pct", 0)
    battery = health_data.get("battery_pct", None)
    charging = health_data.get("battery_charging", False)
    
    def make_bar(pct, color="success"):
        if pct > 85:
            color = "error"
        elif pct > 60:
            color = "warning"
        
        filled = int(pct / 5)
        bar = f"[{color}]" + "█" * filled + "[/]" + "[muted]" + "░" * (20 - filled) + "[/muted]"
        return f"{bar} {pct}%"
        
    lines = []
    lines.append(f"[bold primary]CPU Usage:[/bold primary]     {make_bar(cpu)}")
    lines.append(f"[bold primary]Memory Usage:[/bold primary]  {make_bar(mem)}")
    lines.append(f"[bold primary]Disk Space Used:[/bold primary] {make_bar(disk)}")
    
    if battery is not None:
        bat_icon = "🔌" if charging else ("🔋" if battery > 20 else "🪫")
        bat_status = "Charging" if charging else "Discharging"
        lines.append(f"[bold primary]Battery Status:[/bold primary] {bat_icon} {battery}% ({bat_status})")
        
    uptime = health_data.get("uptime", None)
    if uptime:
        lines.append(f"[bold primary]Uptime:[/bold primary]         {uptime}")
        
    return Panel("\n".join(lines), title="💻 [primary]System Health Dashboard[/primary]", border_style="secondary", box=ROUNDED)
