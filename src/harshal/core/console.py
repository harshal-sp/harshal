import sys
from rich.console import Console
from rich.theme import Theme

# Define a shared theme for the Harshal CLI
harshal_theme = Theme({
    "info": "cyan",
    "warning": "magenta",
    "danger": "bold red",
    "success": "bold green",
    "accent": "bold blue",
    "highlight": "bold yellow",
})

console = Console(theme=harshal_theme, file=sys.stdout)
error_console = Console(theme=harshal_theme, stderr=True)
