import typer
import json
import datetime
from pathlib import Path
from typing import Optional

from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.markdown import Markdown

from harshal.core.database import execute_db, query_db
from harshal.core.xp import add_xp
from harshal.core.platform_utils import play_sound
from harshal.core.ai_engine import AIEngine
from harshal.core.config import ConfigManager

app = typer.Typer(help="Manage productivity todos")
console = Console()

def parse_due_date(nlp_str: Optional[str]) -> Optional[str]:
    """Parse natural language relative dates into standard YYYY-MM-DD strings."""
    if not nlp_str:
        return None
    
    nlp_str = nlp_str.lower().strip()
    today = datetime.date.today()
    
    if nlp_str == "today":
        return today.isoformat()
    elif nlp_str == "tomorrow":
        return (today + datetime.timedelta(days=1)).isoformat()
    elif nlp_str == "yesterday":
        return (today - datetime.timedelta(days=1)).isoformat()
    elif nlp_str in ["this weekend", "weekend"]:
        # Calculate days until Saturday (weekday 5) or Sunday (weekday 6). Target Sunday.
        days_ahead = 6 - today.weekday()
        if days_ahead <= 0:
            days_ahead += 7
        return (today + datetime.timedelta(days=days_ahead)).isoformat()
    
    # Weekdays matching
    weekdays = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
    
    is_next = False
    day_name = nlp_str
    if nlp_str.startswith("next "):
        is_next = True
        day_name = nlp_str[5:]
        
    if day_name in weekdays:
        target_weekday = weekdays.index(day_name)
        current_weekday = today.weekday()
        
        days_ahead = target_weekday - current_weekday
        if days_ahead <= 0:
            days_ahead += 7
        if is_next and days_ahead < 7:
            days_ahead += 7
        return (today + datetime.timedelta(days=days_ahead)).isoformat()
        
    # Standard YYYY-MM-DD parsing test
    try:
        parsed = datetime.datetime.strptime(nlp_str, "%Y-%m-%d").date()
        return parsed.isoformat()
    except ValueError:
        pass
        
    # MM-DD parsing test (append current year)
    try:
        parsed = datetime.datetime.strptime(f"{today.year}-{nlp_str}", "%Y-%m-%d").date()
        # If the date has already passed this year, assume next year
        if parsed < today:
            parsed = parsed.replace(year=today.year + 1)
        return parsed.isoformat()
    except ValueError:
        pass
        
    # If not parseable, return as-is (graceful fallback)
    return nlp_str

def get_confetti_art() -> str:
    """Load confetti ASCII art from data/ascii_art.json."""
    art_path = Path(__file__).parent.parent / "data" / "ascii_art.json"
    if art_path.exists():
        try:
            with open(art_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return "\n".join(data.get("confetti", []))
        except Exception:
            pass
    # Hardcoded fallback
    return (
        "  .   *   .       .  *\n"
        "    *   .   \\ | /  .\n"
        "  *  -  *  - - O - -\n"
        "    .   *   / | \\  *\n"
        "  .   *   .       .  *"
    )

@app.command("add")
def add(
    task: Optional[str] = typer.Argument(None, help="The description of the todo task"),
    due: Optional[str] = typer.Option(None, "--due", "-d", help="Due date (e.g. today, tomorrow, 'next monday', YYYY-MM-DD)"),
    priority: Optional[str] = typer.Option(None, "--priority", "-p", help="Priority level (high, medium, low)")
):
    """
    Add a new todo task with optional due date and priority.
    """
    if not task:
        # Launch Prompt-Toolkit interactive wizard
        from prompt_toolkit.shortcuts import input_dialog, radiolist_dialog
        
        task = input_dialog(
            title="Create New Task",
            text="Enter the task description:"
        ).run()
        if not task:
            console.print("[yellow]Cancelled task creation.[/yellow]")
            return
            
        priority = radiolist_dialog(
            title="Task Priority",
            text="Select priority level:",
            values=[
                ("high", "High"),
                ("medium", "Medium"),
                ("low", "Low")
            ],
            default="medium"
        ).run()
        if not priority:
            console.print("[yellow]Cancelled task creation.[/yellow]")
            return
            
        due = input_dialog(
            title="Task Due Date",
            text="Enter due date (e.g. today, tomorrow, next monday, YYYY-MM-DD) or press Enter to skip:"
        ).run()
        due = due if (due and due.strip()) else None

    # Handle defaults if called via CLI flags partly
    priority = (priority or "medium").lower()
    if priority not in ["high", "medium", "low"]:
        console.print("[red]Priority must be 'high', 'medium', or 'low'.[/red]")
        raise typer.Exit(1)
        
    parsed_due = parse_due_date(due)
    
    try:
        execute_db(
            "INSERT INTO todos (task, due_date, priority, is_done) VALUES (?, ?, ?, 0)",
            (task, parsed_due, priority)
        )
        console.print(f"[green]✓ Added todo:[/green] '{task}' [dim](Priority: {priority}, Due: {parsed_due or 'None'})[/dim]")
    except Exception as e:
        console.print(f"[red]Failed to add todo. Error: {str(e)}[/red]")

@app.command("list")
def list_todos(
    all: bool = typer.Option(False, "--all", "-a", help="Include completed todos in the listing")
):
    """
    List all pending (and optionally completed) todos in a structured table.
    """
    query = "SELECT id, task, due_date, priority, is_done, created_at FROM todos"
    if not all:
        query += " WHERE is_done = 0"
        
    # Sort order: undone first, then by priority (high -> medium -> low), then created_at
    query += " ORDER BY is_done ASC, case priority when 'high' then 1 when 'medium' then 2 when 'low' then 3 else 4 end ASC, created_at DESC"
    
    rows = query_db(query)
    
    if not rows:
        console.print("[yellow]No tasks found. Get started by running [bold]harshal todo add \"your task\"[/bold][/yellow]")
        return
        
    table = Table(title="Todo List", show_header=True, header_style="bold magenta")
    table.add_column("ID", style="dim cyan", justify="right", width=5)
    table.add_column("Status", width=10, justify="center")
    table.add_column("Task", style="white")
    table.add_column("Priority", justify="center", width=12)
    table.add_column("Due Date", style="blue", justify="center", width=12)
    
    # Priority styling map
    prio_style = {
        "high": "bold red",
        "medium": "bold yellow",
        "low": "bold green"
    }

    for row in rows:
        status_text = "[green]✓ Done[/green]" if row["is_done"] else "[red]☐ Pending[/red]"
        prio_val = row["priority"]
        prio_formatted = f"[{prio_style.get(prio_val, 'white')}]{prio_val.upper()}[/{prio_style.get(prio_val, 'white')}]"
        
        due_val = row["due_date"] or "None"
        
        # Add strikethrough styling for completed tasks
        task_text = f"[dim strike]{row['task']}[/dim strike]" if row["is_done"] else row["task"]
        
        table.add_row(
            str(row["id"]),
            status_text,
            task_text,
            prio_formatted,
            due_val
        )

    console.print(table)

@app.command("done")
def done(
    todo_id: int = typer.Argument(..., help="The ID of the todo to mark as completed")
):
    """
    Mark a todo task as completed. Awards XP and plays a success celebration!
    """
    row = query_db("SELECT task, priority, is_done FROM todos WHERE id = ?", (todo_id,), one=True)
    
    if not row:
        console.print(f"[red]Todo with ID {todo_id} not found.[/red]")
        raise typer.Exit(1)
        
    if row["is_done"]:
        console.print(f"[yellow]Todo ID {todo_id} is already completed.[/yellow]")
        return
        
    # Mark as completed
    execute_db("UPDATE todos SET is_done = 1 WHERE id = ?", (todo_id,))
    
    # Award XP based on priority
    xp_mapping = {"high": 75, "medium": 50, "low": 25}
    xp_amount = xp_mapping.get(row["priority"].lower(), 50)
    
    xp_updates = add_xp("todo_completion", xp_amount)
    
    # Celebration!
    play_sound("success")
    confetti = get_confetti_art()
    
    console.print(f"[bold yellow]{confetti}[/bold yellow]")
    
    celebration_msg = (
        f"[bold green]🎉 Great job! Task Completed successfully![/bold green]\n"
        f"[white]\"{row['task']}\"[/white]\n\n"
        f"[bold yellow]+{xp_amount} XP[/bold yellow] awarded!"
    )
    
    if xp_updates["leveled_up"]:
        celebration_msg += f"\n\n[bold gold1]✨ LEVEL UP! You reached Level {xp_updates['new_level']}! ✨[/bold gold1]"
        play_sound("success") # Double chime on level up!
        
    celebration_msg += f"\n[dim]Progress: {xp_updates['xp_in_level']}/{xp_updates['xp_needed_for_next']} XP to Level {xp_updates['new_level'] + 1}[/dim]"
    
    console.print(Panel(celebration_msg, border_style="gold1", expand=False))

@app.command("remove")
def remove(
    todo_id: int = typer.Argument(..., help="The ID of the todo to delete")
):
    """
    Remove/delete a todo task permanently from the database.
    """
    row = query_db("SELECT task FROM todos WHERE id = ?", (todo_id,), one=True)
    if not row:
        console.print(f"[red]Todo with ID {todo_id} not found.[/red]")
        raise typer.Exit(1)
        
    execute_db("DELETE FROM todos WHERE id = ?", (todo_id,))
    console.print(f"[green]✓ Deleted todo ID {todo_id}:[/green] '{row['task']}'")

@app.command("suggest")
def suggest(
    todo_id: Optional[int] = typer.Argument(None, help="Specific Todo ID to break down. If not set, suggests for the highest priority task.")
):
    """
    Use AI to break down a high-priority todo into a series of actionable steps.
    """
    config_manager = ConfigManager()
    ai_engine = AIEngine(config_manager)
    
    if todo_id is not None:
        row = query_db("SELECT id, task, priority FROM todos WHERE id = ? AND is_done = 0", (todo_id,), one=True)
        if not row:
            console.print(f"[red]Pending todo with ID {todo_id} not found.[/red]")
            raise typer.Exit(1)
    else:
        # Search priority: high, then medium, then low
        row = query_db("SELECT id, task, priority FROM todos WHERE is_done = 0 AND priority = 'high' ORDER BY created_at ASC LIMIT 1", one=True)
        if not row:
            row = query_db("SELECT id, task, priority FROM todos WHERE is_done = 0 AND priority = 'medium' ORDER BY created_at ASC LIMIT 1", one=True)
        if not row:
            row = query_db("SELECT id, task, priority FROM todos WHERE is_done = 0 AND priority = 'low' ORDER BY created_at ASC LIMIT 1", one=True)
            
    if not row:
        console.print("[yellow]No pending todos to break down! Go ahead and add some first.[/yellow]")
        return
        
    task_name = row["task"]
    prio = row["priority"]
    
    console.print(f"[cyan]Formulating breakdown suggestions for task:[/cyan] [bold]{task_name}[/bold] [dim]({prio} priority)[/dim]\n")
    
    prompt = (
        f"The user needs to accomplish the following task: '{task_name}'.\n"
        f"Please break this task down into 3-5 clear, highly practical, and actionable sub-steps.\n"
        f"Include short tips for each step if relevant. Keep the response punchy, organized, and helpful."
    )
    
    # We load streaming AI response just like 'ask'
    from harshal.commands.ai import stream_ai_response
    messages = [{"role": "user", "content": prompt}]
    stream_ai_response(messages, ai_engine, use_tools=False)
