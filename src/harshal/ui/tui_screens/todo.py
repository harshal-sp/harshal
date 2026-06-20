from textual.app import ComposeResult
from textual.containers import Container, Horizontal, Vertical, ScrollableContainer
from textual.widgets import Label, Button, Input, Select, Checkbox, Static
from textual.binding import Binding
from rich.panel import Panel

from harshal.core.database import query_db, execute_db
from harshal.core.xp import add_xp
from harshal.core.platform_utils import play_sound

class TodoScreen(Container):
    """The Todo list planner and manager screen."""

    BINDINGS = [
        Binding("ctrl+n", "focus_desc", "Focus New Task", show=False),
        Binding("/", "focus_desc", "Focus New Task", show=False),
        Binding("ctrl+e", "focus_priority", "Focus Priority", show=False),
        Binding("ctrl+k", "save_task", "Save Task", show=False),
    ]

    def compose(self) -> ComposeResult:
        with Horizontal():
            # Left panel: Task Lists
            with Vertical(id="todo-list-container"):
                yield Label("📋 Active Tasks", classes="section-header")
                yield ScrollableContainer(id="active-tasks-list")
                yield Label("✅ Completed Tasks (Recent)", classes="section-header")
                yield ScrollableContainer(id="completed-tasks-list")
            
            # Right panel: Add Task Form
            with Vertical(id="todo-form"):
                yield Label("✨ Create New Task", classes="section-header")
                yield Label("Task Description:")
                yield Input(placeholder="e.g. Finish pyproject.toml configuration", id="todo-task-desc")
                
                yield Label("Priority:")
                yield Select(
                    options=[("High", "high"), ("Medium", "medium"), ("Low", "low")],
                    value="medium",
                    id="todo-priority"
                )
                
                yield Label("Due Date (YYYY-MM-DD or NLP like 'tomorrow'):")
                yield Input(placeholder="optional, e.g. tomorrow", id="todo-due-date")
                
                yield Button("Save Task", id="todo-save-btn", variant="primary")
                yield Static(id="todo-form-feedback")
                yield Label("⌨️ [Ctrl+N] Description\n⌨️ [Ctrl+E] Priority\n⌨️ [Ctrl+K] / [Enter] to Save Task", classes="shortcut-tip")

    def on_mount(self) -> None:
        self.reload_lists()

    def reload_lists(self) -> None:
        """Loads tasks from SQLite and updates both active and completed containers."""
        active_list = self.query_one("#active-tasks-list", ScrollableContainer)
        completed_list = self.query_one("#completed-tasks-list", ScrollableContainer)
        
        # Clear existing
        active_list.query("*").remove()
        completed_list.query("*").remove()
        
        # 1. Load active tasks
        active_todos = query_db("SELECT * FROM todos WHERE is_done = 0 ORDER BY CASE priority WHEN 'high' THEN 1 WHEN 'medium' THEN 2 ELSE 3 END, id ASC")
        if active_todos:
            for todo in active_todos:
                prio = todo["priority"].upper()
                prio_color = {"high": "red", "medium": "yellow", "low": "blue"}.get(todo["priority"].lower(), "white")
                due = f" (Due: {todo['due_date']})" if todo["due_date"] else ""
                
                label_text = f"{todo['task']} [{prio_color}][{prio}][/{prio_color}]{due}"
                cb = Checkbox(label_text, value=False)
                cb.todo_id = todo["id"]
                active_list.mount(cb)
        else:
            active_list.mount(Static("[dim]All caught up! No active tasks.[/dim]", classes="empty-list-label"))
            
        # 2. Load completed tasks
        completed_todos = query_db("SELECT * FROM todos WHERE is_done = 1 ORDER BY id DESC LIMIT 5")
        if completed_todos:
            for todo in completed_todos:
                label_text = f"~{todo['task']}~"
                cb = Checkbox(label_text, value=True)
                cb.todo_id = todo["id"]
                completed_list.mount(cb)
        else:
            completed_list.mount(Static("[dim]No recently completed tasks.[/dim]", classes="empty-list-label"))

    def on_checkbox_changed(self, event: Checkbox.Changed) -> None:
        cb = event.checkbox
        if not hasattr(cb, "todo_id"):
            return
            
        todo_id = cb.todo_id
        checked = event.value
        
        # Update DB
        execute_db("UPDATE todos SET is_done = ? WHERE id = ?", (1 if checked else 0, todo_id))
        
        if checked:
            # Task completed! Add XP and play feedback sound
            xp_reward = 25  # Standard task XP
            add_xp("task_completion", xp_reward)
            play_sound("success")
            
            # Show a brief status bar warning/celebration or update parent dashboard
            self.app.notify(f"Task completed! +{xp_reward} XP", title="Gamification")
            
        # Reload to move items between lists
        self.reload_lists()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "todo-save-btn":
            self.save_new_task()

    def save_new_task(self) -> None:
        desc_input = self.query_one("#todo-task-desc", Input)
        prio_select = self.query_one("#todo-priority", Select)
        due_input = self.query_one("#todo-due-date", Input)
        feedback = self.query_one("#todo-form-feedback", Static)
        
        desc = desc_input.value.strip()
        priority = prio_select.value
        due = due_input.value.strip()
        
        if not desc:
            feedback.update("[bold red]Description cannot be empty![/bold red]")
            return
            
        # Parse due date using existing NLP helper
        from harshal.commands.todo import parse_due_date
        parsed_due = parse_due_date(due) if due else None
        
        # Save to DB
        execute_db(
            "INSERT INTO todos (task, priority, due_date, is_done) VALUES (?, ?, ?, 0)",
            (desc, priority, parsed_due)
        )
        
        feedback.update("[bold green]Task saved successfully![/bold green]")
        
        # Clear form fields
        desc_input.value = ""
        due_input.value = ""
        prio_select.value = "medium"
        
        # Refresh lists
        self.reload_lists()
        
        # Clear feedback message after 3 seconds
        self.set_timer(3.0, lambda: feedback.update(""))

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id in ["todo-task-desc", "todo-due-date"]:
            self.save_new_task()

    def action_focus_desc(self) -> None:
        self.query_one("#todo-task-desc", Input).focus()

    def action_focus_priority(self) -> None:
        self.query_one("#todo-priority", Select).focus()

    def action_save_task(self) -> None:
        self.query_one("#todo-save-btn", Button).press()
