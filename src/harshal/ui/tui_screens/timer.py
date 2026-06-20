from textual.app import ComposeResult
from textual.containers import Container, Vertical, Horizontal
from textual.widgets import Label, Button, ProgressBar
from textual.binding import Binding
from rich.align import Align

from harshal.core.xp import add_xp
from harshal.core.platform_utils import play_sound

class PomodoroTimerScreen(Container):
    """The Pomodoro Focus timer screen."""

    can_focus = True

    BINDINGS = [
        Binding("space", "toggle_timer", "Start/Pause Timer", show=False),
        Binding("ctrl+k", "toggle_timer", "Start/Pause Timer", show=False),
        Binding("r", "reset_timer", "Reset Timer", show=False),
    ]

    def compose(self) -> ComposeResult:
        with Vertical(id="timer-content-container"):
            yield Label("⏱️ Focus Session", id="timer-title")
            yield Label("Get ready to focus...", id="timer-state-label")
            yield Label("25:00", id="timer-display")
            yield ProgressBar(id="timer-progress", total=1500, show_eta=False, show_percentage=False)
            
            with Horizontal(id="timer-controls"):
                yield Button("Start", id="timer-start-btn", variant="success")
                yield Button("Pause", id="timer-pause-btn", variant="warning")
                yield Button("Reset", id="timer-reset-btn", variant="error")
                
            yield Label("Complete a 25-minute session to earn 50 XP! 🚀", id="timer-xp-tip")
            yield Label("⌨️ [Space] / [Ctrl+K] Start/Pause  •  [R] Reset", classes="shortcut-tip")

    def on_mount(self) -> None:
        self.total_seconds = 25 * 60
        self.seconds_remaining = self.total_seconds
        self.timer_active = False
        
        # Setup periodic 1-second timer (disabled initially)
        self.tick_timer = self.set_interval(1.0, self.tick, pause=True)
        self.update_display()

    def update_display(self) -> None:
        """Calculates minutes and seconds and updates TUI widgets."""
        mins, secs = divmod(self.seconds_remaining, 60)
        display_str = f"{mins:02d}:{secs:02d}"
        
        self.query_one("#timer-display", Label).update(display_str)
        
        # Progress updates
        pbar = self.query_one("#timer-progress", ProgressBar)
        pbar.progress = self.total_seconds - self.seconds_remaining

    def tick(self) -> None:
        """Countdown callback that runs every 1.0 seconds when timer is active."""
        if self.seconds_remaining > 0:
            self.seconds_remaining -= 1
            self.update_display()
        else:
            self.timer_completed()

    def timer_completed(self) -> None:
        """Executes completion logic: adds XP, plays chime sound, triggers alerts."""
        self.pause_timer()
        play_sound("success")
        
        # Gamification
        xp_reward = 50
        add_xp("pomodoro_session", xp_reward)
        
        self.app.notify("Great job! Focus session completed! +50 XP", title="Pomodoro Complete")
        self.query_one("#timer-state-label", Label).update("🎉 Session Completed! Take a break!")
        
        # Offer break arcade shortcut
        self.query_one("#timer-xp-tip", Label).update("🏆 You earned 50 XP! Ready for a Break? Try the [bold yellow]Break Arcade[/bold yellow]! 🕹️")
        
        self.seconds_remaining = self.total_seconds
        self.update_display()

    def start_timer(self) -> None:
        if not self.timer_active:
            self.timer_active = True
            self.tick_timer.resume()
            self.query_one("#timer-state-label", Label).update("🔥 Focus Mode Active! Deep Work...")
            self.query_one("#timer-start-btn", Button).visible = False
            self.query_one("#timer-pause-btn", Button).visible = True

    def pause_timer(self) -> None:
        if self.timer_active:
            self.timer_active = False
            self.tick_timer.pause()
            self.query_one("#timer-state-label", Label).update("⏸️ Session Paused")
            self.query_one("#timer-start-btn", Button).visible = True
            self.query_one("#timer-pause-btn", Button).visible = False

    def reset_timer(self) -> None:
        self.pause_timer()
        self.seconds_remaining = self.total_seconds
        self.update_display()
        self.query_one("#timer-state-label", Label).update("Get ready to focus...")
        self.query_one("#timer-xp-tip", Label).update("Complete a 25-minute session to earn 50 XP! 🚀")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "timer-start-btn":
            self.start_timer()
        elif event.button.id == "timer-pause-btn":
            self.pause_timer()
        elif event.button.id == "timer-reset-btn":
            self.reset_timer()

    def action_toggle_timer(self) -> None:
        if self.timer_active:
            self.pause_timer()
        else:
            self.start_timer()

    def action_reset_timer(self) -> None:
        self.reset_timer()
