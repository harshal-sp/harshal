import sys

# Reconfigure console streams to use UTF-8 on Windows to prevent UnicodeEncodeError
if sys.platform.startswith("win"):
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    if hasattr(sys.stderr, "reconfigure"):
        try:
            sys.stderr.reconfigure(encoding="utf-8")
        except Exception:
            pass

from rich.console import Console
from rich.theme import Theme
from rich.panel import Panel

THEMES = {
    "fun": Theme({
        "primary": "bold #FFD700",      # Gold
        "secondary": "bold #FF69B4",    # Hot Pink
        "success": "bold #00FF00",      # Lime
        "warning": "bold #FFA500",      # Orange
        "error": "bold #FF4500",        # OrangeRed
        "danger": "bold #FF4500",      # Alias for error
        "info": "bold #00BFFF",         # DeepSkyBlue
        "accent": "bold #FF00FF",       # Magenta
        "highlight": "bold #FF00FF",    # Alias for accent
        "muted": "#808080"
    }),
    "serious": Theme({
        "primary": "bold #FFFFFF",      # White
        "secondary": "bold #708090",    # SlateGray
        "success": "#2E8B57",           # SeaGreen
        "warning": "#DAA520",           # Goldenrod
        "error": "#B22222",             # Firebrick
        "danger": "#B22222",
        "info": "#4682B4",              # SteelBlue
        "accent": "#808080",            # Gray
        "highlight": "#FFFFFF",
        "muted": "#696969"
    }),
    "cyber": Theme({
        "primary": "bold #39FF14",      # Neon Green
        "secondary": "bold #8A2BE2",    # BlueViolet
        "success": "bold #00FFFF",      # Cyan
        "warning": "bold #FFFF00",      # Yellow
        "error": "bold #FF007F",        # Neon Pink
        "danger": "bold #FF007F",
        "info": "bold #00E5FF",         # Neon Cyan
        "accent": "bold #BD00FF",       # Neon Purple
        "highlight": "bold #00FFFF",
        "muted": "#555555"
    }),
    "cute": Theme({
        "primary": "bold #FFB7C5",      # Cherry Blossom Pink
        "secondary": "bold #E0B0FF",    # Mauve
        "success": "bold #98FB98",      # Pale Green
        "warning": "bold #FDFD96",      # Pastel Yellow
        "error": "bold #FF6B6B",        # Pastel Red
        "danger": "bold #FF6B6B",
        "info": "bold #AEC6CF",         # Pastel Blue
        "accent": "bold #F4C2C2",       # Baby Pink
        "highlight": "bold #FFB7C5",
        "muted": "#D3D3D3"
    })
}

# Default console instance
console = Console(theme=THEMES["fun"])
_has_pushed_theme = True
current_theme_name = "fun"

def set_theme(theme_name: str):
    """
    Sets the active personality theme for the global console.
    """
    global current_theme_name, _has_pushed_theme
    if theme_name not in THEMES:
        theme_name = "fun"
    
    if _has_pushed_theme:
        try:
            console.pop_theme()
        except Exception:
            pass
            
    console.push_theme(THEMES[theme_name])
    _has_pushed_theme = True
    current_theme_name = theme_name

# Initialize with default
set_theme("fun")

def get_style(style_name: str) -> str:
    """
    Get the style definition of a given style_name under the current theme.
    """
    theme = THEMES.get(current_theme_name, THEMES["fun"])
    return theme.styles.get(style_name, "")

def print_success(message: str, *args, **kwargs):
    """
    Prints a success message with theme-appropriate styling and personality.
    """
    prefixes = {
        "fun": "🎉 [success]SUCCESS:[/success] ",
        "serious": "[success]✓[/success] ",
        "cyber": "[primary]✓[/primary] [success]SUCCESS //[/success] ",
        "cute": "🌸 [success](｡◕‿◕｡) Success![/success] "
    }
    prefix = prefixes.get(current_theme_name, prefixes["fun"])
    console.print(f"{prefix}{message}", *args, **kwargs)

def print_warning(message: str, *args, **kwargs):
    """
    Prints a warning banner with theme-appropriate styling and personality.
    """
    prefixes = {
        "fun": "⚠️ [warning]WARNING:[/warning] ",
        "serious": "[warning]![/warning] ",
        "cyber": "[warning][!] WARNING //[/warning] ",
        "cute": "🧸 [warning](o_O) Warning![/warning] "
    }
    prefix = prefixes.get(current_theme_name, prefixes["fun"])
    
    if kwargs.pop("banner", False):
        panel = Panel(
            f"{prefix}{message}",
            border_style="warning",
            title="[warning]System Alert[/warning]",
            title_align="left"
        )
        console.print(panel, *args, **kwargs)
    else:
        console.print(f"{prefix}{message}", *args, **kwargs)

def print_error(message: str, *args, **kwargs):
    """
    Prints an error message with theme-appropriate styling and personality.
    """
    prefixes = {
        "fun": "💥 [error]ERROR:[/error] ",
        "serious": "[error]✗[/error] ",
        "cyber": "[error][-] ERROR //[/error] ",
        "cute": "🥺 [error](｡╯3╰｡) Error![/error] "
    }
    prefix = prefixes.get(current_theme_name, prefixes["fun"])
    console.print(f"{prefix}{message}", *args, file=sys.stderr, **kwargs)

def print_info(message: str, *args, **kwargs):
    """
    Prints an info message with theme-appropriate styling and personality.
    """
    prefixes = {
        "fun": "💡 [info]INFO:[/info] ",
        "serious": "[info]ℹ[/info] ",
        "cyber": "[info][*] INFO //[/info] ",
        "cute": "🎀 [info](◕‿◕✿) Info![/info] "
    }
    prefix = prefixes.get(current_theme_name, prefixes["fun"])
    console.print(f"{prefix}{message}", *args, **kwargs)
