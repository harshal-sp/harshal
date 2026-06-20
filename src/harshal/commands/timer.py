import time
import typer
from rich.console import Console
from rich.progress import Progress, BarColumn, TextColumn, TimeRemainingColumn
from rich.panel import Panel

from harshal.core.xp import add_xp
from harshal.core.platform_utils import play_sound, trigger_notification
from harshal.core.ai_engine import AIEngine
from harshal.core.config import ConfigManager

app = typer.Typer(help="Focus timer and Pomodoro companion")
console = Console()

def fetch_break_suggestion(break_mins: int) -> str:
    """Query AIEngine for a quick, creative break suggestion."""
    config_manager = ConfigManager()
    ai_engine = AIEngine(config_manager)
    
    query = (
        f"Suggest one healthy, refreshing physical or mental break activity (under 15 words) "
        f"suitable for a {break_mins}-minute work break. Do not use formatting, markdown, or intro. Just the suggestion."
    )
    
    # Simple non-streaming completion for rapid display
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
        
    # Standard fallbacks
    fallbacks = [
        "Do a quick 2-minute shoulder stretch and stand up.",
        "Drink a glass of fresh water and rest your eyes.",
        "Take 5 deep abdominal breaths and look out the window.",
        "Walk around your room or desk for a few paces.",
        "Do a quick neck roll stretch to release tension."
    ]
    import random
    return random.choice(fallbacks)

@app.command("pomodoro")
def pomodoro(
    work: int = typer.Option(25, "--work", "-w", help="Duration of the work session in minutes"),
    break_time: int = typer.Option(5, "--break", "-b", help="Duration of the break session in minutes")
):
    """
    Start a Pomodoro focus timer. Awards XP and suggests AI break activities!
    """
    total_work_seconds = work * 60
    total_break_seconds = break_time * 60
    
    console.print(Panel(
        f"[bold green]Session Goal:[/bold green] Focus intensely for [bold]{work}[/bold] minutes.\n"
        f"[bold blue]Rewards:[/bold blue] +{work * 4} XP upon successful completion!\n\n"
        f"[dim]Press Ctrl+C to cancel/abort the timer at any point.[/dim]",
        title="⏱️ Pomodoro Focus Mode",
        border_style="green",
        expand=False
    ))
    
    # Sound chime to start
    play_sound("info")
    
    completed_work = False
    try:
        with Progress(
            TextColumn("[bold green]{task.description}"),
            BarColumn(complete_style="green", finished_style="bold green", bar_width=40),
            TextColumn("[bold white]{task.percentage:>3.0f}%"),
            TimeRemainingColumn(),
            console=console
        ) as progress:
            task = progress.add_task("Focusing...", total=total_work_seconds)
            while not progress.finished:
                time.sleep(1)
                progress.update(task, advance=1)
        completed_work = True
    except KeyboardInterrupt:
        console.print("\n[red]✗ Focus timer interrupted and stopped.[/red]")
        raise typer.Exit(1)
        
    if completed_work:
        # Alert sounds & notification
        play_sound("success")
        time.sleep(0.3)
        play_sound("success")
        
        trigger_notification(
            "Pomodoro Finished!", 
            f"Focus session of {work} minutes completed. Time for a break!"
        )
        
        # Award XP
        xp_to_add = work * 4
        xp_updates = add_xp("pomodoro_completion", xp_to_add)
        
        console.print(Panel(
            f"[bold green]🎉 Focus session complete! Splendid work![/bold green]\n"
            f"[bold yellow]+{xp_to_add} XP[/bold yellow] earned!\n\n"
            f"[dim]XP Level: {xp_updates['new_level']} ({xp_updates['xp_in_level']}/{xp_updates['xp_needed_for_next']})[/dim]",
            border_style="yellow",
            expand=False
        ))
        
        if xp_updates["leveled_up"]:
            console.print(f"[bold gold1]✨ LEVEL UP! You reached Level {xp_updates['new_level']}! ✨[/bold gold1]")
            play_sound("success")
            
        # AI Break Suggestion
        suggestion = fetch_break_suggestion(break_time)
        console.print(Panel(
            f"[bold yellow]💡 Harshal's Break Suggestion:[/bold yellow]\n{suggestion}",
            title="☕ Refresh Time",
            border_style="blue",
            expand=False
        ))
        
        # Break Timer
        console.print(f"\n[bold blue]Starting your {break_time}-minute break timer now...[/bold blue]\n")
        try:
            with Progress(
                TextColumn("[bold blue]{task.description}"),
                BarColumn(complete_style="blue", finished_style="bold blue", bar_width=40),
                TextColumn("[bold white]{task.percentage:>3.0f}%"),
                TimeRemainingColumn(),
                console=console
            ) as progress:
                task = progress.add_task("Break remaining", total=total_break_seconds)
                while not progress.finished:
                    time.sleep(1)
                    progress.update(task, advance=1)
        except KeyboardInterrupt:
            console.print("\n[yellow]Break timer skipped.[/yellow]")
            return
            
        # End break sounds & notification
        play_sound("warning")
        trigger_notification("Break Over!", "Time to get back to work! Start another round when ready.")
        console.print("\n[bold green]✓ Break finished! Ready for another focus session? Run `harshal timer pomodoro`[/bold green]\n")
