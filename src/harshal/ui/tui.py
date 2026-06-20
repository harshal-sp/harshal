from textual.app import App, ComposeResult
from textual.containers import Container, Horizontal, Vertical
from textual.widgets import Header, Footer, Button, Label, ContentSwitcher
from textual.binding import Binding

from harshal.ui.tui_screens.dashboard import DashboardScreen
from harshal.ui.tui_screens.chat import ChatScreen
from harshal.ui.tui_screens.todo import TodoScreen
from harshal.ui.tui_screens.notes import NotesScreen
from harshal.ui.tui_screens.timer import PomodoroTimerScreen
from harshal.ui.tui_screens.game import GameScreen
from harshal.ui.tui_screens.system import SystemScreen
from harshal.ui.tui_screens.settings import SettingsScreen

class HarshalTUIApp(App):
    """The central fullscreen console environment for Harshal."""

    TITLE = "🤖 HARSHAL COGNITIVE CORE"
    SUB_TITLE = "Interactive AI Terminal Companion"
    
    # Path to CSS file relative to this python file or absolute
    CSS_PATH = "tui.tcss"

    BINDINGS = [
        Binding("ctrl+q", "quit", "Quit App", show=True),
        Binding("ctrl+b", "toggle_sidebar", "Toggle Sidebar", show=True),
        Binding("ctrl+t", "cycle_theme", "Cycle Theme", show=True),
        Binding("ctrl+d", "show_screen('dash')", "Dashboard", show=True),
        Binding("ctrl+a", "show_screen('chat')", "AI Chat", show=True),
        Binding("ctrl+p", "show_screen('todo')", "Todo Planner", show=True),
        Binding("ctrl+j", "show_screen('notes')", "Journal", show=True),
        Binding("ctrl+f", "show_screen('timer')", "Focus Timer", show=True),
        Binding("ctrl+g", "show_screen('game')", "Arcade Game", show=True),
        Binding("ctrl+s", "show_screen('system')", "System Matrix", show=True),
        Binding("ctrl+o", "show_screen('settings')", "Settings", show=True),
        Binding("1", "show_screen('dash')", "Dashboard", show=False),
        Binding("2", "show_screen('chat')", "AI Chat", show=False),
        Binding("3", "show_screen('todo')", "Todo Planner", show=False),
        Binding("4", "show_screen('notes')", "Journal", show=False),
        Binding("5", "show_screen('timer')", "Focus Timer", show=False),
        Binding("6", "show_screen('game')", "Arcade Game", show=False),
        Binding("7", "show_screen('system')", "System Matrix", show=False),
        Binding("8", "show_screen('settings')", "Settings", show=False),
    ]

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        
        with Horizontal(id="main-body"):
            # Left Navigation Sidebar
            with Vertical(id="sidebar"):
                yield Label("🧭 NAVIGATION", id="sidebar-title")
                yield Button("🏠 Dashboard  [Ctrl+D]", id="btn-dash", classes="nav-button")
                yield Button("💬 AI Chat     [Ctrl+A]", id="btn-chat", classes="nav-button")
                yield Button("📋 Todo List   [Ctrl+P]", id="btn-todo", classes="nav-button")
                yield Button("📓 Journal     [Ctrl+J]", id="btn-notes", classes="nav-button")
                yield Button("⏱️ Focus Timer [Ctrl+F]", id="btn-timer", classes="nav-button")
                yield Button("🕹️ Break Game  [Ctrl+G]", id="btn-game", classes="nav-button")
                yield Button("📈 Sys Matrix  [Ctrl+S]", id="btn-system", classes="nav-button")
                yield Button("⚙️ Settings    [Ctrl+O]", id="btn-settings", classes="nav-button")
                yield Label("🎨 THEMES", id="sidebar-theme-title")
                yield Button("Toggle Dark/Light", id="btn-theme", variant="default", classes="nav-button")
            
            # Right Content Container containing all screens
            with Vertical(id="main-content"):
                with ContentSwitcher(id="main-switcher", initial="screen-dash"):
                    yield DashboardScreen(id="screen-dash")
                    yield ChatScreen(id="screen-chat")
                    yield TodoScreen(id="screen-todo")
                    yield NotesScreen(id="screen-notes")
                    yield PomodoroTimerScreen(id="screen-timer")
                    yield GameScreen(id="screen-game")
                    yield SystemScreen(id="screen-system")
                    yield SettingsScreen(id="screen-settings")
                    
        yield Footer()

    def action_show_screen(self, screen_name: str) -> None:
        """Action handler linked to numeric bindings to switch screens."""
        self.query_one("#main-switcher", ContentSwitcher).current = f"screen-{screen_name}"
        self.notify(f"Switched to {screen_name.upper()} view", title="Navigation")

    def action_toggle_sidebar(self) -> None:
        """Toggles sidebar visibility with Ctrl+B."""
        sidebar = self.query_one("#sidebar", Vertical)
        sidebar.visible = not sidebar.visible

    def action_cycle_theme(self) -> None:
        """Toggles between dark and light modes with Ctrl+T."""
        if hasattr(self, "theme"):
            self.theme = "textual-light" if self.theme == "textual-dark" else "textual-dark"
        elif hasattr(self, "dark"):
            self.dark = not self.dark
        self.notify("Toggled display theme mode.", title="Visuals")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        """Main button click event handler for navigation sidebar."""
        button_id = event.button.id
        switcher = self.query_one("#main-switcher", ContentSwitcher)
        
        mapping = {
            "btn-dash": "screen-dash",
            "btn-chat": "screen-chat",
            "btn-todo": "screen-todo",
            "btn-notes": "screen-notes",
            "btn-timer": "screen-timer",
            "btn-game": "screen-game",
            "btn-system": "screen-system",
            "btn-settings": "screen-settings",
        }
        
        if button_id in mapping:
            switcher.current = mapping[button_id]
        elif button_id == "btn-theme":
            self.action_cycle_theme()
        elif button_id == "dash-add-task-btn":
            switcher.current = "screen-todo"
            self.query_one("#todo-task-desc", Input).focus()
            self.notify("Focused description field", title="Todo Planner")
        elif button_id == "dash-view-tasks-btn":
            switcher.current = "screen-todo"
            self.query_one("#active-tasks-list").focus()

if __name__ == "__main__":
    app = HarshalTUIApp()
    app.run()
