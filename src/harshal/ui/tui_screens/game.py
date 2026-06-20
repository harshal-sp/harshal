from __future__ import annotations
import random
import time

from textual.app import ComposeResult
from textual.containers import Vertical, Horizontal, Container
from textual.message import Message
from textual.widgets import Static, Button, Label, Input
from textual.binding import Binding
from textual.reactive import reactive

from harshal.core.xp import add_xp
from harshal.core.platform_utils import play_sound

# ---------------------------------------------------------------------------
# Code snippets for the Typist game
# ---------------------------------------------------------------------------
TYPIST_SNIPPETS = [
    "for i in range(10): print(i)",
    "def add(a, b): return a + b",
    "x = [i**2 for i in range(5)]",
    "if __name__ == '__main__': main()",
    "try: x = int(input()) except: pass",
    "lambda x, y: x if x > y else y",
    "dict.get(key, default_value)",
    "sorted(lst, key=lambda x: x[1])",
    "with open('f.txt') as f: data = f.read()",
    "print(', '.join(map(str, mylist)))",
    "int *p = malloc(sizeof(int) * n);",
    "for (int i=0; i<n; i++) arr[i] = 0;",
    "std::sort(v.begin(), v.end());",
    "auto it = map.find(key);",
    "vector<int> v(n, 0);",
]

# ---------------------------------------------------------------------------
# Syntax pairs for the Memory Match game (16 cards = 8 pairs)
# ---------------------------------------------------------------------------
MEMORY_PAIRS = [
    ("try", "except"),
    ("malloc", "free"),
    ("open", "close"),
    ("push", "pop"),
    ("encode", "decode"),
    ("import", "export"),
    ("async", "await"),
    ("lock", "unlock"),
]


# ===========================================================================
# GAME 1 — Task Snake
# ===========================================================================
class SnakeGame(Static):
    """Classic Task Snake game widget."""

    can_focus = True

    BINDINGS = [
        Binding("up", "change_dir('up')", "Up", show=False),
        Binding("down", "change_dir('down')", "Down", show=False),
        Binding("left", "change_dir('left')", "Left", show=False),
        Binding("right", "change_dir('right')", "Right", show=False),
        Binding("space", "toggle_game", "Start/Pause", show=False),
        Binding("ctrl+k", "toggle_game", "Start/Pause", show=False),
        Binding("r", "reset_game", "Reset", show=False),
    ]

    def compose(self) -> ComposeResult:
        with Vertical(id="game-container"):
            yield Label("🕹️  TASK SNAKE", id="game-title")
            yield Label(
                "Eat the bugs (🐛) to gain XP! Avoid walls and yourself.",
                id="game-subtitle",
            )
            yield Static(id="game-board-view")
            with Horizontal(id="game-controls"):
                yield Button("Start Game", id="game-start-btn", variant="success")
                yield Button("Reset Board", id="game-reset-btn", variant="error")
                yield Button("◀ Back", id="snake-back-btn", classes="game-back-btn")
                yield Label("SCORE: 0  |  XP: 0", id="game-score-label")
            yield Label(
                "⌨️  [Space]/[Ctrl+K] Play/Pause  •  [R] Reset  •  [↑↓←→] Move",
                classes="shortcut-tip",
            )

    def on_mount(self) -> None:
        self.grid_rows = 15
        self.grid_cols = 35
        self.reset_game_state()
        self.render_board()
        self.game_timer = self.set_interval(0.15, self.game_tick, pause=True)

    def reset_game_state(self) -> None:
        self.snake = [(7, 15), (7, 16), (7, 17)]
        self.direction = "left"
        self.score = 0
        self.xp_earned = 0
        self.is_playing = False
        self.game_over = False
        self.spawn_food()

    def spawn_food(self) -> None:
        while True:
            r = random.randint(1, self.grid_rows - 2)
            c = random.randint(1, self.grid_cols - 2)
            if (r, c) not in self.snake:
                self.food = (r, c)
                self.food_char = random.choice(["🐛", "📝", "🐞"])
                break

    def action_change_dir(self, new_dir: str) -> None:
        opposites = {"up": "down", "down": "up", "left": "right", "right": "left"}
        if opposites.get(new_dir) != self.direction:
            self.direction = new_dir

    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id
        if bid == "game-start-btn":
            if not self.is_playing and not self.game_over:
                self.is_playing = True
                self.game_timer.resume()
                self.focus()
                event.button.label = "Pause"
            elif self.is_playing:
                self.is_playing = False
                self.game_timer.pause()
                event.button.label = "Resume"
            elif self.game_over:
                self.game_over = False
                self.reset_game_state()
                self.render_board()
                self.is_playing = True
                self.game_timer.resume()
                self.focus()
                event.button.label = "Pause"
        elif bid == "game-reset-btn":
            self.game_timer.pause()
            self.reset_game_state()
            self.render_board()
            self.query_one("#game-start-btn", Button).label = "Start Game"
            self.query_one("#game-score-label", Label).update("SCORE: 0  |  XP: 0")
        elif bid == "snake-back-btn":
            # Pause and notify parent GameScreen to go back
            self.game_timer.pause()
            self.is_playing = False
            # Post a custom message up the DOM
            self.post_message(GameScreen.GoToMenu())

    def game_tick(self) -> None:
        if not self.is_playing or self.game_over:
            return
        head_r, head_c = self.snake[-1]
        if self.direction == "up":
            new_head = (head_r - 1, head_c)
        elif self.direction == "down":
            new_head = (head_r + 1, head_c)
        elif self.direction == "left":
            new_head = (head_r, head_c - 1)
        else:
            new_head = (head_r, head_c + 1)

        nr, nc = new_head
        if nr <= 0 or nr >= self.grid_rows - 1 or nc <= 0 or nc >= self.grid_cols - 1:
            self.trigger_game_over()
            return
        if new_head in self.snake:
            self.trigger_game_over()
            return

        self.snake.append(new_head)
        if new_head == self.food:
            self.score += 10
            self.xp_earned += 2
            add_xp("retro_game_bug", 2)
            try:
                play_sound("success")
            except Exception:
                pass
            self.spawn_food()
        else:
            self.snake.pop(0)

        self.query_one("#game-score-label", Label).update(
            f"SCORE: {self.score}  |  XP: {self.xp_earned}"
        )
        self.render_board()

    def trigger_game_over(self) -> None:
        self.game_over = True
        self.is_playing = False
        self.game_timer.pause()
        bonus = self.score // 2
        if bonus > 0:
            add_xp("retro_game_session", bonus)
            self.xp_earned += bonus
        self.app.notify(
            f"Game Over! Score: {self.score}. Earned {self.xp_earned} XP!",
            title="Task Snake",
        )
        self.query_one("#game-score-label", Label).update(
            f"SCORE: {self.score}  |  TOTAL XP: {self.xp_earned} (GAME OVER)"
        )
        self.query_one("#game-start-btn", Button).label = "Play Again"
        self.render_board()

    def render_board(self) -> None:
        board = []
        for r in range(self.grid_rows):
            row_cells = []
            for c in range(self.grid_cols):
                if r == 0 or r == self.grid_rows - 1 or c == 0 or c == self.grid_cols - 1:
                    row_cells.append("▒")
                elif (r, c) == self.food:
                    row_cells.append(self.food_char)
                elif (r, c) == self.snake[-1]:
                    row_cells.append("🟢" if self.game_over else "🔵")
                elif (r, c) in self.snake:
                    row_cells.append("S")
                else:
                    row_cells.append(" ")
            board.append("".join(row_cells))
        canvas = "\n".join(board)
        if self.game_over:
            canvas += "\n\n   [bold red]  💥 GAME OVER 💥  [/bold red]"
            canvas += f"\n   Score saved. Earned {self.xp_earned} XP!"
        self.query_one("#game-board-view", Static).update(canvas)

    def action_toggle_game(self) -> None:
        self.query_one("#game-start-btn", Button).press()

    def action_reset_game(self) -> None:
        self.query_one("#game-reset-btn", Button).press()


# ===========================================================================
# GAME 2 — Code Speed Typist
# ===========================================================================
class TyperGame(Static):
    """Code Speed Typist game widget."""

    wpm: reactive[int] = reactive(0)
    accuracy: reactive[float] = reactive(100.0)

    def compose(self) -> ComposeResult:
        with Vertical(id="typer-container"):
            yield Label("⌨️  CODE SPEED TYPIST", id="typer-title")
            yield Label(
                "Type the snippet below as fast as you can — WPM & accuracy tracked!",
                id="typer-subtitle",
            )
            yield Static("", id="typer-code-view")
            yield Input(placeholder="Start typing here...", id="typer-input")
            yield Label(
                "WPM: —  |  Accuracy: —  |  Status: Press Enter a new snippet",
                id="typer-stats-label",
            )
            with Horizontal(id="game-controls"):
                yield Button("New Snippet", id="typer-new-btn", variant="primary")
                yield Button("◀ Back", id="typer-back-btn", classes="game-back-btn")

    def on_mount(self) -> None:
        self._start_time: float | None = None
        self._current_snippet = ""
        self._load_snippet()

    def _load_snippet(self) -> None:
        self._current_snippet = random.choice(TYPIST_SNIPPETS)
        self._start_time = None
        self.query_one("#typer-code-view", Static).update(
            f"[bold green]{self._current_snippet}[/bold green]"
        )
        inp = self.query_one("#typer-input", Input)
        inp.value = ""
        inp.placeholder = "Start typing here..."
        self.query_one("#typer-stats-label", Label).update(
            "WPM: —  |  Accuracy: —  |  ⏳ Type the snippet above"
        )

    def on_input_changed(self, event: Input.Changed) -> None:
        if event.input.id != "typer-input":
            return
        typed = event.value
        if not typed:
            self._start_time = None
            return
        if self._start_time is None:
            self._start_time = time.monotonic()

        target = self._current_snippet
        # Live accuracy
        correct = sum(1 for a, b in zip(typed, target) if a == b)
        acc = (correct / max(len(typed), 1)) * 100

        elapsed = time.monotonic() - self._start_time
        words = len(typed.split())
        wpm = int((words / max(elapsed, 1)) * 60)

        # Check completion
        if typed == target:
            bonus_xp = max(5, 50 - wpm // 3)  # faster → fewer XP (balanced)
            xp_award = min(30, wpm // 2) + 5
            add_xp("typist_complete", xp_award)
            try:
                play_sound("success")
            except Exception:
                pass
            self.app.notify(
                f"✅ Done! {wpm} WPM  |  {acc:.0f}% accuracy  |  +{xp_award} XP!",
                title="Code Typist",
            )
            self.query_one("#typer-stats-label", Label).update(
                f"[bold green]✅ COMPLETE![/bold green]  WPM: {wpm}  |  Accuracy: {acc:.1f}%  |  +{xp_award} XP"
            )
            self._start_time = None
        else:
            color = "green" if typed == target[: len(typed)] else "red"
            self.query_one("#typer-stats-label", Label).update(
                f"[{color}]WPM: {wpm}[/{color}]  |  Accuracy: {acc:.1f}%  |  Keep going..."
            )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "typer-new-btn":
            self._load_snippet()
            self.query_one("#typer-input", Input).focus()
        elif event.button.id == "typer-back-btn":
            self.post_message(GameScreen.GoToMenu())


# ===========================================================================
# GAME 3 — Syntax Memory Match
# ===========================================================================
class MemoryGame(Static):
    """4×4 Syntax Memory Match game widget."""

    def compose(self) -> ComposeResult:
        with Vertical(id="memory-container"):
            yield Label("🧠  SYNTAX MEMORY MATCH", id="memory-title")
            yield Label(
                "Find the matching programming keyword pairs! Click cards to reveal.",
                id="memory-subtitle",
            )
            with Container(id="memory-grid"):
                # 16 buttons, IDs assigned after shuffle in on_mount
                for i in range(16):
                    yield Button("?", id=f"mem-card-{i}", classes="memory-card memory-card-hidden")
            yield Label("Pairs matched: 0 / 8", id="memory-status-label")
            with Horizontal(id="game-controls"):
                yield Button("New Game", id="memory-new-btn", variant="primary")
                yield Button("◀ Back", id="memory-back-btn", classes="game-back-btn")

    def on_mount(self) -> None:
        self._init_game()

    def _init_game(self) -> None:
        # Build a flat list of 16 values (8 pairs shuffled)
        flat = []
        for a, b in MEMORY_PAIRS:
            flat.extend([a, b])
        random.shuffle(flat)
        self._cards: list[str] = flat          # card values
        self._revealed: list[bool] = [False] * 16
        self._matched: list[bool] = [False] * 16
        self._flipped: list[int] = []          # indices currently face-up (not matched)
        self._pairs_matched = 0
        self._lock = False

        for i in range(16):
            btn = self.query_one(f"#mem-card-{i}", Button)
            btn.label = "?"
            btn.remove_class("memory-card-revealed", "memory-card-matched")
            btn.add_class("memory-card-hidden")
            btn.disabled = False

        self.query_one("#memory-status-label", Label).update("Pairs matched: 0 / 8")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id or ""
        if bid == "memory-new-btn":
            self._init_game()
            return
        if bid == "memory-back-btn":
            self.post_message(GameScreen.GoToMenu())
            return
        if not bid.startswith("mem-card-"):
            return

        idx = int(bid.split("-")[-1])
        if self._lock or self._matched[idx] or self._revealed[idx]:
            return

        # Reveal this card
        self._revealed[idx] = True
        self._flipped.append(idx)
        btn = self.query_one(f"#mem-card-{idx}", Button)
        btn.label = self._cards[idx]
        btn.remove_class("memory-card-hidden")
        btn.add_class("memory-card-revealed")

        if len(self._flipped) == 2:
            self._lock = True
            self.set_timer(0.8, self._check_match)

    def _check_match(self) -> None:
        i, j = self._flipped
        val_i = self._cards[i]
        val_j = self._cards[j]

        # A match if they are a known pair (either order)
        def is_pair(a: str, b: str) -> bool:
            return any(
                (a == x and b == y) or (a == y and b == x)
                for x, y in MEMORY_PAIRS
            )

        if is_pair(val_i, val_j):
            self._matched[i] = True
            self._matched[j] = True
            self._pairs_matched += 1
            for idx in (i, j):
                btn = self.query_one(f"#mem-card-{idx}", Button)
                btn.remove_class("memory-card-revealed", "memory-card-hidden")
                btn.add_class("memory-card-matched")
                btn.disabled = True
            try:
                play_sound("success")
            except Exception:
                pass
            if self._pairs_matched == 8:
                xp = 20
                add_xp("memory_game_win", xp)
                self.app.notify(
                    f"🎉 You matched all pairs! +{xp} XP!", title="Memory Match"
                )
                self.query_one("#memory-status-label", Label).update(
                    f"[bold green]🎉 All 8 pairs matched! +{xp} XP awarded![/bold green]"
                )
            else:
                self.query_one("#memory-status-label", Label).update(
                    f"Pairs matched: {self._pairs_matched} / 8  ✅"
                )
        else:
            # Flip back
            for idx in (i, j):
                self._revealed[idx] = False
                btn = self.query_one(f"#mem-card-{idx}", Button)
                btn.label = "?"
                btn.remove_class("memory-card-revealed")
                btn.add_class("memory-card-hidden")

        self._flipped = []
        self._lock = False


# ===========================================================================
# ARCADE MENU
# ===========================================================================
class ArcadeMenu(Static):
    """Game selection hub shown on launch."""

    def compose(self) -> ComposeResult:
        with Vertical(id="arcade-menu-container"):
            yield Label("🕹️  HARSHAL RETRO ARCADE HUB", id="arcade-title")
            yield Label(
                "Choose a game to play. Earn XP and beat your high scores!",
                id="arcade-subtitle",
            )
            with Horizontal(id="arcade-games-row"):
                # Snake card
                with Vertical(classes="arcade-card"):
                    yield Label("🐍  Task Snake", classes="arcade-game-title")
                    yield Label(
                        "Classic snake game.\nEat bugs & tasks to\ngrow and earn XP!",
                        classes="arcade-game-desc",
                    )
                    yield Button(
                        "▶ Play Snake",
                        id="menu-play-snake",
                        variant="success",
                        classes="arcade-play-btn",
                    )
                # Typist card
                with Vertical(classes="arcade-card"):
                    yield Label("⌨️  Code Typist", classes="arcade-game-title")
                    yield Label(
                        "Type code snippets as\nfast as you can!\nTrack WPM & accuracy.",
                        classes="arcade-game-desc",
                    )
                    yield Button(
                        "▶ Play Typist",
                        id="menu-play-typist",
                        variant="primary",
                        classes="arcade-play-btn",
                    )
                # Memory card
                with Vertical(classes="arcade-card"):
                    yield Label("🧠  Memory Match", classes="arcade-game-title")
                    yield Label(
                        "Flip and match coding\nsyntax keyword pairs\nin a 4×4 grid!",
                        classes="arcade-game-desc",
                    )
                    yield Button(
                        "▶ Play Memory",
                        id="menu-play-memory",
                        variant="warning",
                        classes="arcade-play-btn",
                    )
            yield Label(
                "💡 Tip: Play games during Pomodoro breaks to earn bonus XP!",
                classes="shortcut-tip",
            )

    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id
        if bid == "menu-play-snake":
            self.post_message(GameScreen.SelectGame("snake"))
        elif bid == "menu-play-typist":
            self.post_message(GameScreen.SelectGame("typist"))
        elif bid == "menu-play-memory":
            self.post_message(GameScreen.SelectGame("memory"))


# ===========================================================================
# GAME SCREEN — Top-level container that manages the switcher
# ===========================================================================
class GameScreen(Container):
    """
    Retro Arcade Hub — orchestrates the menu and individual game widgets
    using a manual show/hide approach for full compatibility.
    """

    # Custom messages
    class GoToMenu(Message):
        """Posted by a game widget to navigate back to the Arcade Menu."""

    class SelectGame(Message):
        """Posted by the Arcade Menu to launch a specific game."""
        def __init__(self, game: str) -> None:
            super().__init__()
            self.game = game

    can_focus = True

    def compose(self) -> ComposeResult:
        yield ArcadeMenu(id="view-menu")
        yield SnakeGame(id="view-snake")
        yield TyperGame(id="view-typist")
        yield MemoryGame(id="view-memory")

    def on_mount(self) -> None:
        # Show only the menu on start
        self._show("menu")

    # ------------------------------------------------------------------
    # Message handlers
    # ------------------------------------------------------------------
    def on_game_screen_go_to_menu(self, message: "GameScreen.GoToMenu") -> None:
        self._show("menu")

    def on_game_screen_select_game(self, message: "GameScreen.SelectGame") -> None:
        self._show(message.game)

    # ------------------------------------------------------------------
    # View switcher helper
    # ------------------------------------------------------------------
    def _show(self, view: str) -> None:
        views = {
            "menu": "#view-menu",
            "snake": "#view-snake",
            "typist": "#view-typist",
            "memory": "#view-memory",
        }
        for name, selector in views.items():
            widget = self.query_one(selector, Static)
            if name == view:
                widget.styles.display = "block"
            else:
                widget.styles.display = "none"

        # When switching to snake, re-focus the game widget
        if view == "snake":
            try:
                self.query_one("#view-snake", SnakeGame).focus()
            except Exception:
                pass
