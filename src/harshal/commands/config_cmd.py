import typer
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from harshal.core.config import ConfigManager

app = typer.Typer(help="Manage Harshal configuration settings")
console = Console()

def flatten_dict(d: dict, parent_key: str = '', sep: str = '.') -> dict:
    """Helper to flatten a nested dictionary into dot-notation keys."""
    items = []
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        else:
            items.append((new_key, v))
    return dict(items)

@app.command("setup")
def setup():
    """
    Run the interactive setup wizard to configure Harshal.
    """
    manager = ConfigManager()
    manager.run_setup_wizard()
    
    # Prompt user to run path bootstrapping after configuring settings
    import typer
    if typer.confirm("\nWould you like to configure system executable paths and shell integration for Harshal?", default=True):
        from harshal.core.installer import bootstrap_paths
        bootstrap_paths()

@app.command("show")
def show():
    """
    Display all current configurations in a beautiful table.
    """
    manager = ConfigManager()
    config = manager.load()
    
    if not config:
        console.print("[yellow]No configuration found. Please run [bold]harshal config setup[/bold] to initialize.[/yellow]")
        return

    flat = flatten_dict(config)
    
    table = Table(title="Harshal Configurations", show_header=True, header_style="bold magenta")
    table.add_column("Setting Key", style="cyan", no_wrap=True)
    table.add_column("Value", style="green")

    for k, v in sorted(flat.items()):
        display_val = str(v)
        # Mask API keys for security
        if "api_key" in k.lower() and v:
            val_str = str(v)
            display_val = "*" * 8 + val_str[-4:] if len(val_str) > 4 else "*" * len(val_str)
        table.add_row(k, display_val)

    console.print(table)

@app.command("get")
def get(key: str = typer.Argument(..., help="The setting key to fetch (e.g. user.name, ai.provider)")):
    """
    Retrieve the value of a specific configuration key.
    """
    manager = ConfigManager()
    val = manager.get(key)
    if val is None:
        console.print(f"[red]Key '{key}' not found in configuration.[/red]")
    else:
        # Mask key if it's api_key
        if "api_key" in key.lower():
            val_str = str(val)
            val = "*" * 8 + val_str[-4:] if len(val_str) > 4 else "*" * len(val_str)
        console.print(f"[cyan]{key}[/cyan] = [green]{val}[/green]")

@app.command("set")
def set_val(
    key: str = typer.Argument(..., help="The setting key to modify (e.g. user.theme, ai.model)"),
    value: str = typer.Argument(..., help="The value to assign")
):
    """
    Set a configuration key to a specified value.
    """
    manager = ConfigManager()
    
    # Try parsing value to appropriate type
    if value.lower() == 'true':
        typed_val = True
    elif value.lower() == 'false':
        typed_val = False
    else:
        try:
            typed_val = int(value)
        except ValueError:
            try:
                typed_val = float(value)
            except ValueError:
                typed_val = value

    manager.set(key, typed_val)
    
    # Mask print if api_key
    display_val = str(typed_val)
    if "api_key" in key.lower() and display_val:
        display_val = "*" * 8 + display_val[-4:] if len(display_val) > 4 else "*" * len(display_val)
        
    console.print(f"[green]✓ Set [bold]{key}[/bold] to [bold]{display_val}[/bold][/green]")

@app.command("reset")
def reset():
    """
    Reset all configurations.
    """
    confirm = typer.confirm("Are you sure you want to delete all configuration settings and start fresh?")
    if confirm:
        manager = ConfigManager()
        if manager.exists():
            try:
                manager.config_path.unlink()
                console.print("[green]✓ Configuration file successfully deleted.[/green]")
            except Exception as e:
                console.print(f"[red]Failed to delete configuration file. Error: {str(e)}[/red]")
        else:
            console.print("[yellow]No configuration file existed to delete.[/yellow]")
        
        # Re-initialize configuration
        manager.save({})
        console.print("[green]✓ Configuration reset to empty.[/green]")
    else:
        console.print("[yellow]Reset cancelled.[/yellow]")
