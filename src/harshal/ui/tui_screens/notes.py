import shutil
import subprocess
from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical, ScrollableContainer
from textual.widgets import Label, Button, ListView, ListItem, Static, TextArea
from textual.binding import Binding
from rich.markdown import Markdown

from harshal.core.notes_store import (
    list_notes, read_note, add_note, update_note, delete_note,
    get_notes_dir, get_notes_count,
)

class NotesScreen(Container):
    """File-based Notes viewer/editor with Glow integration."""

    BINDINGS = [
        Binding("ctrl+n", "new_note", "New Note", show=False),
        Binding("ctrl+e", "toggle_edit", "Toggle Edit", show=False),
        Binding("ctrl+k", "save_note", "Save Note", show=False),
        Binding("ctrl+g", "open_glow", "Open Glow", show=False),
        Binding("/", "focus_list", "Focus Notes List", show=False),
    ]

    def compose(self) -> ComposeResult:
        with Horizontal():
            with Vertical(id="notes-sidebar"):
                yield Label("Notes", id="notes-header")
                yield ListView(id="notes-list")
                with Horizontal(id="notes-sidebar-actions"):
                    yield Button("New", id="notes-new-btn", variant="primary")
                    yield Button("Glow", id="notes-glow-btn", variant="success")

            with Vertical(id="note-editor-pane"):
                yield ScrollableContainer(Static(id="note-preview-pane"), id="note-preview-container")
                yield TextArea(id="note-edit-area", show_line_numbers=True)
                with Horizontal(id="note-editor-actions"):
                    yield Button("Save", id="note-save-btn", variant="success")
                    yield Button("Delete", id="note-delete-btn", variant="error")
                    yield Static(id="notes-feedback-label")
                yield Label(
                    "[Ctrl+N] New  [Ctrl+E] Edit  [Ctrl+K] Save  [Ctrl+G] Glow  [/] List",
                    classes="shortcut-tip",
                    markup=False,
                )

    def on_mount(self) -> None:
        self.active_note_filename = None
        self.reload_notes_list()

    def reload_notes_list(self) -> None:
        """Load notes from files and populate list view."""
        notes = list_notes(limit=100)
        list_view = self.query_one("#notes-list", ListView)
        list_view.clear()

        for n in notes:
            tags_str = " ".join(n["tags"][:2]) if n["tags"] else ""
            tags_badge = f" [{tags_str}]" if tags_str else ""
            date_str = n["date"][:10] if n["date"] else ""
            preview = n["preview"][:25] if n["preview"] else "Untitled"
            if len(n.get("preview", "")) > 25:
                preview += "..."

            lbl = Label(f"{preview}{tags_badge} ({date_str})")
            item = ListItem(lbl)
            item.note_filename = n["filename"]
            list_view.append(item)

        if not notes:
            self.show_empty_state()

    def show_empty_state(self) -> None:
        preview = self.query_one("#note-preview-pane", Static)
        preview.update("[dim]No notes found. Create a new note to get started![/dim]")
        self.query_one("#note-edit-area", TextArea).visible = False
        self.query_one("#note-preview-container", ScrollableContainer).visible = True
        self.query_one("#note-save-btn", Button).visible = False
        self.query_one("#note-delete-btn", Button).visible = False

    def load_note(self, filename: str) -> None:
        """Fetch note content and display in preview."""
        self.active_note_filename = filename
        note = read_note(filename)

        if note:
            preview = self.query_one("#note-preview-pane", Static)
            preview.update(Markdown(note["content"]))

            editor = self.query_one("#note-edit-area", TextArea)
            editor.text = note["content"]
            editor.visible = False

            self.query_one("#note-preview-container", ScrollableContainer).visible = True
            self.query_one("#note-save-btn", Button).visible = False
            self.query_one("#note-delete-btn", Button).visible = True
            self.query_one("#note-save-btn", Button).text = "Save"

    def on_list_view_selected(self, event: ListView.Selected) -> None:
        item = event.item
        if item and hasattr(item, "note_filename"):
            self.load_note(item.note_filename)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "notes-new-btn":
            self.create_new_note()
        elif event.button.id == "note-delete-btn":
            self.delete_current_note()
        elif event.button.id == "note-save-btn":
            self.save_current_note()
        elif event.button.id == "notes-glow-btn":
            self.action_open_glow()

    def create_new_note(self) -> None:
        """Switch to editing a blank note."""
        self.active_note_filename = None

        self.query_one("#note-preview-container", ScrollableContainer).visible = False

        editor = self.query_one("#note-edit-area", TextArea)
        editor.text = "# New Note\n\n"
        editor.visible = True
        editor.focus()

        self.query_one("#note-save-btn", Button).visible = True
        self.query_one("#note-save-btn", Button).text = "Create"
        self.query_one("#note-delete-btn", Button).visible = False

    def save_current_note(self) -> None:
        editor = self.query_one("#note-edit-area", TextArea)
        content = editor.text.strip()
        feedback = self.query_one("#notes-feedback-label", Static)

        if not content:
            feedback.update("[bold red]Cannot be empty![/bold red]")
            return

        if self.active_note_filename is None:
            add_note(content, ["note"])
            feedback.update("[bold green]Created![/bold green]")
        else:
            update_note(self.active_note_filename, content)
            feedback.update("[bold green]Saved![/bold green]")

        self.reload_notes_list()

        self.query_one("#note-edit-area", TextArea).visible = False
        self.query_one("#note-preview-container", ScrollableContainer).visible = True
        self.query_one("#note-save-btn", Button).visible = False

        if self.active_note_filename is None:
            newest = list_notes(limit=1)
            if newest:
                self.load_note(newest[0]["filename"])
        else:
            self.load_note(self.active_note_filename)

        self.set_timer(2.0, lambda: feedback.update(""))

    def delete_current_note(self) -> None:
        if self.active_note_filename is not None:
            delete_note(self.active_note_filename)
            self.active_note_filename = None
            self.reload_notes_list()
            self.app.notify("Note deleted.", title="Notes")
            self.show_empty_state()

    def on_click(self, event) -> None:
        preview_container = self.query_one("#note-preview-container", ScrollableContainer)
        editor = self.query_one("#note-edit-area", TextArea)

        if self.active_note_filename is not None and preview_container.visible:
            preview_container.visible = False
            editor.visible = True
            editor.focus()
            self.query_one("#note-save-btn", Button).visible = True
            self.query_one("#note-save-btn", Button).text = "Save"

    def action_new_note(self) -> None:
        self.create_new_note()

    def action_toggle_edit(self) -> None:
        if self.active_note_filename is None:
            self.create_new_note()
            return

        preview_container = self.query_one("#note-preview-container", ScrollableContainer)
        editor = self.query_one("#note-edit-area", TextArea)

        if preview_container.visible:
            preview_container.visible = False
            editor.visible = True
            editor.focus()
            self.query_one("#note-save-btn", Button).visible = True
            self.query_one("#note-save-btn", Button).text = "Save"
        else:
            preview_container.visible = True
            editor.visible = False
            self.query_one("#note-save-btn", Button).visible = False

    def action_save_note(self) -> None:
        if self.query_one("#note-edit-area", TextArea).visible:
            self.save_current_note()

    def action_open_glow(self) -> None:
        """Launch Glow TUI in the notes directory."""
        glow = shutil.which("glow")
        if not glow:
            for p in [
                __import__("pathlib").Path.home() / "go" / "bin" / "glow",
                __import__("pathlib").Path("/usr/local/bin/glow"),
                __import__("pathlib").Path("/opt/homebrew/bin/glow"),
            ]:
                if p.is_file():
                    glow = str(p)
                    break

        if not glow:
            self.app.notify("Glow not installed. Run: curl -sS https://raw.githubusercontent.com/charmbracelet/glow/main/install.sh | sh", title="Glow", severity="warning")
            return

        notes_dir = str(get_notes_dir())
        self.app.notify(f"Launching Glow in {notes_dir}...", title="Glow")
        subprocess.Popen(
            [glow, notes_dir],
            cwd=notes_dir,
        )

    def action_focus_list(self) -> None:
        self.query_one("#notes-list", ListView).focus()
