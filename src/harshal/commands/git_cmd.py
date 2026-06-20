import subprocess
import typer
from rich.panel import Panel
from rich.table import Table
from harshal.core.console import console
from harshal.core.ai import query_ai
from harshal.core.database import add_xp

app = typer.Typer(help="Git-centric helper tools")

def run_git_command(args: list[str]) -> tuple[int, str]:
    """Run a git command and return (exit_code, stdout)."""
    try:
        res = subprocess.run(
            ["git"] + args,
            capture_output=True,
            text=True,
            shell=True if subprocess.os.name == 'nt' else False
        )
        return res.returncode, res.stdout.strip() or res.stderr.strip()
    except FileNotFoundError:
        return -1, "Git is not installed or not in PATH."

def is_git_repo() -> bool:
    """Check if the current directory is a git repository."""
    code, _ = run_git_command(["rev-parse", "--is-inside-work-tree"])
    return code == 0

@app.command()
def status():
    """Display a beautiful, custom colorized git status."""
    if not is_git_repo():
        console.print("[danger]Error: Not a git repository (or any of the parent directories)[/danger]")
        raise typer.Exit(1)
        
    code, output = run_git_command(["status", "--porcelain"])
    
    if code != 0:
        console.print(f"[danger]Failed to run git status: {output}[/danger]")
        raise typer.Exit(1)
        
    if not output:
        console.print("[success]✨ Clean working directory. Nothing to commit! [/success]")
        return
        
    staged = []
    unstaged = []
    untracked = []
    
    for line in output.splitlines():
        if len(line) < 3:
            continue
        state = line[:2]
        file_path = line[3:]
        
        # Staged status (first char)
        if state[0] in ("M", "A", "D", "R", "C"):
            staged.append((state[0], file_path))
            
        # Unstaged status (second char)
        if state[1] in ("M", "D"):
            unstaged.append((state[1], file_path))
        elif state == "??":
            untracked.append(file_path)
            
    table = Table(title="Git Status Dashboard", border_style="blue", show_header=False)
    table.add_column("Type", style="bold")
    table.add_column("Files")
    
    if staged:
        staged_str = "\n".join(f"[green]  {state} {file}[/green]" for state, file in staged)
        table.add_row("[green]Staged Changes[/green]", staged_str)
        
    if unstaged:
        unstaged_str = "\n".join(f"[yellow]  {state} {file}[/yellow]" for state, file in unstaged)
        table.add_row("[yellow]Unstaged Changes[/yellow]", unstaged_str)
        
    if untracked:
        untracked_str = "\n".join(f"[cyan]  ? {file}[/cyan]" for file in untracked)
        table.add_row("[cyan]Untracked Files[/cyan]", untracked_str)
        
    console.print(table)
    add_xp("git_status", 5)

@app.command()
def smart_commit():
    """Analyze git diff, generate an AI commit message, and commit."""
    if not is_git_repo():
        console.print("[danger]Error: Not a git repository.[/danger]")
        raise typer.Exit(1)
        
    # Check if there are staged changes
    code, diff = run_git_command(["diff", "--cached"])
    if code != 0:
        console.print(f"[danger]Failed to get git diff: {diff}[/danger]")
        raise typer.Exit(1)
        
    if not diff:
        # Check if there are any unstaged changes
        _, unstaged_status = run_git_command(["status", "--porcelain"])
        if not unstaged_status:
            console.print("[info]No changes to commit.[/info]")
            return
            
        # Ask to stage all
        confirm_stage = typer.confirm("No staged changes found. Stage all changes now?")
        if not confirm_stage:
            console.print("[warning]Aborted. Please stage changes first using `git add`.[/warning]")
            return
            
        run_git_command(["add", "-A"])
        _, diff = run_git_command(["diff", "--cached"])
        if not diff:
            console.print("[danger]Failed to stage changes.[/danger]")
            return
            
    # Query AI for commit message
    prompt = (
        "You are a git helper. Write a single-line Conventional Commit message based on this git diff. "
        "Format: <type>(<scope>): <short summary> in lowercase. "
        "Keep it under 72 characters. Do not include any formatting or explanation, just the commit message itself. "
        f"Diff:\n{diff[:4000]}"
    )
    
    with console.status("[accent]Analyzing diff and drafting commit message...[/accent]"):
        commit_msg = query_ai(prompt)
        
    console.print(f"\n[bold]Proposed Commit Message:[/bold] [yellow]{commit_msg}[/yellow]\n")
    
    choice = typer.prompt("Approve commit? [y/n/edit]", default="y").lower()
    
    if choice == "y":
        code, commit_out = run_git_command(["commit", "-m", commit_msg])
        if code == 0:
            console.print(f"[success]Commited successfully![/success]\n{commit_out}")
            add_xp("smart_commit", 20)
        else:
            console.print(f"[danger]Failed to commit: {commit_out}[/danger]")
    elif choice == "edit":
        custom_msg = typer.prompt("Enter commit message")
        if custom_msg:
            code, commit_out = run_git_command(["commit", "-m", custom_msg])
            if code == 0:
                console.print(f"[success]Commited successfully![/success]\n{commit_out}")
                add_xp("git_commit", 10)
            else:
                console.print(f"[danger]Failed to commit: {commit_out}[/danger]")
    else:
        console.print("[warning]Commit aborted.[/warning]")

@app.command()
def explain(
    history: int = typer.Option(None, "--history", "-l", help="Explain history of last N commits instead of working directory diff")
):
    """Explain the current unstaged changes or git commit history using AI."""
    if not is_git_repo():
        console.print("[danger]Error: Not a git repository.[/danger]")
        raise typer.Exit(1)
        
    if history:
        code, log = run_git_command(["log", f"-n", str(history), "--oneline", "-p"])
        if code != 0 or not log:
            console.print("[danger]Could not fetch commit history.[/danger]")
            raise typer.Exit(1)
        target = f"history of the last {history} commits"
        diff_data = log
    else:
        code, diff = run_git_command(["diff"])
        if not diff:
            # If no unstaged, check staged
            _, diff = run_git_command(["diff", "--cached"])
            target = "staged changes"
        else:
            target = "unstaged changes"
            
        if not diff:
            console.print("[info]No changes to explain.[/info]")
            return
        diff_data = diff
        
    prompt = (
        f"Explain these git {target} in plain, easy-to-understand developer terms. "
        "Summarize what features are being added or bugs fixed, and what files are modified. "
        f"Keep it concise. Diff:\n{diff_data[:5000]}"
    )
    
    with console.status(f"[accent]Generating explanation for git {target}...[/accent]"):
        explanation = query_ai(prompt)
        
    console.print(Panel(explanation, title=f"Git Explanation: {target.capitalize()}", border_style="blue"))
    add_xp("git_explain", 15)

def git_buddy_add():
    """Guided staging of files."""
    code, output = run_git_command(["status", "--porcelain"])
    if code != 0:
        console.print(f"[danger]Failed to get git status: {output}[/danger]")
        return
        
    if not output:
        console.print("[success]Working directory is clean. No changes to stage.[/success]")
        return
        
    lines = output.splitlines()
    files = []
    for line in lines:
        if len(line) < 3:
            continue
        state = line[:2]
        file_path = line[3:]
        files.append((state, file_path))
        
    table = Table(title="Staging Area", border_style="blue", show_header=True)
    table.add_column("Index", style="cyan")
    table.add_column("State", style="bold")
    table.add_column("File Path")
    
    for idx, (state, file_path) in enumerate(files, 1):
        state_colored = state
        if 'M' in state:
            state_colored = f"[yellow]{state}[/yellow]"
        elif 'A' in state:
            state_colored = f"[green]{state}[/green]"
        elif '?' in state:
            state_colored = f"[red]{state}[/red]"
        elif 'D' in state:
            state_colored = f"[red]{state}[/red]"
        table.add_row(str(idx), state_colored, file_path)
        
    console.print(table)
    console.print("[dim]Options: Enter a comma-separated list of indices (e.g. '1,3,4'), 'all' to stage all, or 'q' to cancel.[/dim]")
    sel = typer.prompt("Select files to stage", default="q").strip().lower()
    
    if sel == 'q':
        return
    elif sel == 'all':
        code, out = run_git_command(["add", "-A"])
        if code == 0:
            console.print("[success]Successfully staged all changes![/success]")
            add_xp("git_stage", 5)
        else:
            console.print(f"[danger]Failed: {out}[/danger]")
    elif not sel:
        return
    else:
        try:
            indices = [int(i.strip()) for i in sel.split(",") if i.strip()]
            valid_files = []
            for idx in indices:
                if 1 <= idx <= len(files):
                    valid_files.append(files[idx - 1][1])
                else:
                    console.print(f"[warning]Index {idx} is out of range. Skipping.[/warning]")
            
            if not valid_files:
                console.print("[warning]No valid files selected.[/warning]")
                return
                
            for file in valid_files:
                code, out = run_git_command(["add", file])
                if code == 0:
                    console.print(f"[success]Staged: {file}[/success]")
                else:
                    console.print(f"[danger]Failed to stage {file}: {out}[/danger]")
            add_xp("git_stage", 2 * len(valid_files))
        except ValueError:
            console.print("[danger]Invalid input format. Use numbers separated by commas.[/danger]")

def git_buddy_backdate():
    """Create a commit with a custom timestamp in the past."""
    code, diff = run_git_command(["diff", "--cached"])
    if code != 0:
        console.print(f"[danger]Failed to check staged changes: {diff}[/danger]")
        return
    if not diff:
        console.print("[warning]No staged changes to commit. Please stage files first.[/warning]")
        return
        
    msg = typer.prompt("Enter commit message").strip()
    if not msg:
        console.print("[warning]Commit message cannot be empty.[/warning]")
        return
        
    console.print("\n[bold]Select Backdated Timestamp Format:[/bold]")
    console.print("  [1] Relative (e.g. '1 hour ago', '2 days ago', 'yesterday')")
    console.print("  [2] ISO / Custom Date String (e.g. '2026-06-18 14:00:00')")
    choice = typer.prompt("Select option", default="1")
    
    date_str = ""
    if choice == "1":
        relative = typer.prompt("Enter relative offset", default="yesterday").strip()
        date_str = relative
    elif choice == "2":
        date_str = typer.prompt("Enter exact timestamp (YYYY-MM-DD HH:MM:SS)", default="2026-06-18 12:00:00").strip()
    else:
        console.print("[warning]Invalid option. Aborting.[/warning]")
        return
        
    if not date_str:
        return
        
    import os
    env = os.environ.copy()
    env["GIT_AUTHOR_DATE"] = date_str
    env["GIT_COMMITTER_DATE"] = date_str
    
    try:
        res = subprocess.run(
            ["git", "commit", "-m", msg, "--date", date_str],
            capture_output=True,
            text=True,
            env=env,
            shell=True if os.name == 'nt' else False
        )
        if res.returncode == 0:
            console.print(f"[success]Backdated commit successful![/success]\n{res.stdout.strip()}")
            add_xp("git_backdate", 25)
        else:
            console.print(f"[danger]Failed to commit: {res.stderr.strip() or res.stdout.strip()}[/danger]")
    except Exception as e:
        console.print(f"[danger]Error running backdated commit: {e}[/danger]")

def git_buddy_branches():
    """Visual list of branches and branch switcher."""
    code, output = run_git_command(["branch", "-a", "--format=%(HEAD) %(refname:short) %(upstream:track) %(contents:subject)"])
    if code != 0:
        console.print(f"[danger]Failed to fetch branches: {output}[/danger]")
        return
        
    lines = output.splitlines()
    branches = []
    
    table = Table(title="Git Branches", border_style="blue", show_header=True)
    table.add_column("Index", style="cyan")
    table.add_column("Active", justify="center")
    table.add_column("Branch Name", style="bold")
    table.add_column("Tracking", style="magenta")
    table.add_column("Last Commit Subject", style="dim")
    
    for idx, line in enumerate(lines, 1):
        parts = line.strip().split(" ", 3)
        is_active = parts[0] == "*"
        name = parts[1] if len(parts) > 1 else ""
        tracking = parts[2] if len(parts) > 2 else ""
        subject = parts[3] if len(parts) > 3 else ""
        
        branches.append(name)
        active_str = "🟢" if is_active else ""
        name_str = f"[green]{name}[/green]" if is_active else name
        
        table.add_row(str(idx), active_str, name_str, tracking, subject)
        
    console.print(table)
    console.print("[dim]Options: Enter branch index to checkout, 'n' to create a new branch, or 'q' to cancel.[/dim]")
    sel = typer.prompt("Select action", default="q").strip().lower()
    
    if sel == 'q':
        return
    elif sel == 'n':
        new_branch = typer.prompt("Enter new branch name").strip()
        if new_branch:
            code, out = run_git_command(["checkout", "-b", new_branch])
            if code == 0:
                console.print(f"[success]Created and switched to new branch: {new_branch}[/success]")
                add_xp("git_branch_create", 10)
            else:
                console.print(f"[danger]Failed to create branch: {out}[/danger]")
    else:
        try:
            idx = int(sel)
            if 1 <= idx <= len(branches):
                target_branch = branches[idx - 1]
                code, out = run_git_command(["checkout", target_branch])
                if code == 0:
                    console.print(f"[success]Switched to branch: {target_branch}[/success]")
                    add_xp("git_checkout", 5)
                else:
                    console.print(f"[danger]Failed to checkout: {out}[/danger]")
            else:
                console.print("[warning]Index out of range.[/warning]")
        except ValueError:
            console.print("[danger]Invalid input format.[/danger]")

def git_buddy_reset():
    """Safely reset commits with explanations."""
    console.print("\n[bold yellow]Git Reset Assistant:[/bold yellow]")
    console.print("[green]Soft Reset (--soft):[/green] Moves branch head backward, but keeps all code changes staged in your editor. (Safe)")
    console.print("[red]Hard Reset (--hard):[/red] Moves branch head backward and [bold danger]permanently deletes[/bold danger] all uncommitted work. (Dangerous!)")
    
    mode = typer.prompt("Choose reset type (soft/hard)", default="soft").lower().strip()
    if mode not in ("soft", "hard"):
        console.print("[warning]Invalid reset type. Aborting.[/warning]")
        return
        
    target = typer.prompt("Enter reset target (e.g. 'HEAD~1' to undo last commit)", default="HEAD~1").strip()
    if not target:
        return
        
    if mode == "hard":
        console.print("[bold danger]⚠️ WARNING: A hard reset will erase all unstaged and uncommitted changes! This cannot be undone.[/bold danger]")
        confirm = typer.prompt("Type 'RESET' to confirm hard reset", default="").strip()
        if confirm != "RESET":
            console.print("[info]Reset aborted.[/info]")
            return
            
    code, out = run_git_command(["reset", f"--{mode}", target])
    if code == 0:
        console.print(f"[success]Successfully executed git reset --{mode} {target}![/success]")
        add_xp("git_reset", 15)
    else:
        console.print(f"[danger]Failed to reset: {out}[/danger]")

def git_buddy_conflicts():
    """Help resolve merge conflicts interactively."""
    code, out = run_git_command(["diff", "--name-only", "--diff-filter=U"])
    if code != 0:
        console.print(f"[danger]Failed to check conflicts: {out}[/danger]")
        return
        
    if not out.strip():
        console.print("[success]✨ No active merge conflicts detected! Working directory looks good.[/success]")
        return
        
    conflict_files = [f.strip() for f in out.strip().split("\n") if f.strip()]
    console.print(f"\n[bold yellow]Conflict files found ({len(conflict_files)}):[/bold yellow]")
    for idx, file in enumerate(conflict_files, 1):
        console.print(f"  [{idx}] {file}")
        
    sel = typer.prompt("Select file index to resolve (or 'q' to cancel)", default="q").strip().lower()
    if sel == 'q':
        return
        
    try:
        idx = int(sel)
        if not (1 <= idx <= len(conflict_files)):
            console.print("[warning]Invalid index.[/warning]")
            return
        target_file = conflict_files[idx - 1]
    except ValueError:
        console.print("[danger]Invalid input.[/danger]")
        return
        
    try:
        with open(target_file, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
    except Exception as e:
        console.print(f"[danger]Failed to read file: {e}[/danger]")
        return
        
    in_conflict = False
    current_block = []
    incoming_block = []
    conflicts = []
    
    current_marker_idx = -1
    marker_equal_idx = -1
    marker_end_idx = -1
    
    for i, line in enumerate(lines):
        if line.startswith("<<<<<<<"):
            in_conflict = True
            current_marker_idx = i
            current_block = []
            incoming_block = []
            marker_equal_idx = -1
        elif line.startswith("======="):
            marker_equal_idx = i
        elif line.startswith(">>>>>>>"):
            in_conflict = False
            marker_end_idx = i
            branch_name = line.split(">>>>>>>", 1)[1].strip()
            conflicts.append({
                "start": current_marker_idx,
                "equal": marker_equal_idx,
                "end": marker_end_idx,
                "current": current_block,
                "incoming": incoming_block,
                "branch": branch_name
            })
        elif in_conflict:
            if marker_equal_idx == -1 or i < marker_equal_idx:
                current_block.append(line)
            else:
                incoming_block.append(line)
                
    if not conflicts:
        console.print("[warning]No merge markers found in file. It might have been modified already.[/warning]")
        return
        
    console.print(f"\nFound [bold yellow]{len(conflicts)}[/bold yellow] conflict block(s) in [cyan]{target_file}[/cyan].")
    
    conflict_resolutions = {}
    for idx, c in enumerate(conflicts, 1):
        console.print(f"\n--- [bold]Conflict Block {idx} of {len(conflicts)}[/bold] (Incoming branch: {c['branch']}) ---")
        current_text = "".join(c['current']) or "<Empty>\n"
        incoming_text = "".join(c['incoming']) or "<Empty>\n"
        
        from rich.columns import Columns
        panel_curr = Panel(current_text, title="Current changes (HEAD)", border_style="green", expand=False)
        panel_inc = Panel(incoming_text, title=f"Incoming changes ({c['branch']})", border_style="blue", expand=False)
        console.print(Columns([panel_curr, panel_inc]))
        
        console.print("\n[bold]Select resolution action:[/bold]")
        console.print("  [1] Keep Current changes (HEAD)")
        console.print("  [2] Keep Incoming changes")
        console.print("  [3] Keep Both (Current first, then Incoming)")
        console.print("  [4] Keep Both (Incoming first, then Current)")
        console.print("  [5] Custom (Let AI write a merged version)")
        console.print("  [s] Skip this block (leave conflict markers)")
        
        choice = typer.prompt("Select option", default="1").lower().strip()
        
        if choice == "1":
            conflict_resolutions[idx] = c['current']
        elif choice == "2":
            conflict_resolutions[idx] = c['incoming']
        elif choice == "3":
            conflict_resolutions[idx] = c['current'] + c['incoming']
        elif choice == "4":
            conflict_resolutions[idx] = c['incoming'] + c['current']
        elif choice == "5":
            with console.status("[accent]AI merging conflict blocks...[/accent]"):
                prompt = (
                    f"Resolve the git merge conflict for file '{target_file}'.\n"
                    f"Current changes (HEAD):\n{current_text}\n"
                    f"Incoming changes ({c['branch']}):\n{incoming_text}\n"
                    f"Output ONLY the resolved, merged text. Do not include any explanation or conflict markers."
                )
                merged_text = query_ai(prompt)
            console.print(Panel(merged_text, title="AI Resolved Output", border_style="yellow"))
            if typer.confirm("Keep AI merge?", default=True):
                conflict_resolutions[idx] = [l + "\n" for l in merged_text.splitlines()]
            else:
                conflict_resolutions[idx] = None
        else:
            conflict_resolutions[idx] = None
            
    new_file_lines = []
    last_idx = 0
    for idx, c in enumerate(conflicts, 1):
        new_file_lines.extend(lines[last_idx:c['start']])
        resolution = conflict_resolutions[idx]
        if resolution is not None:
            new_file_lines.extend(resolution)
        else:
            new_file_lines.extend(lines[c['start']:c['end'] + 1])
        last_idx = c['end'] + 1
    new_file_lines.extend(lines[last_idx:])
    
    try:
        with open(target_file, "w", encoding="utf-8") as f:
            f.writelines(new_file_lines)
        console.print(f"[success]Resolved and wrote updates to {target_file}![/success]")
        
        if typer.confirm(f"Stage resolved file {target_file} now?", default=True):
            code, stage_out = run_git_command(["add", target_file])
            if code == 0:
                console.print(f"[success]Successfully staged {target_file}![/success]")
                add_xp("git_conflict_resolve", 30)
            else:
                console.print(f"[danger]Failed to stage resolved file: {stage_out}[/danger]")
    except Exception as e:
        console.print(f"[danger]Failed to write resolved file: {e}[/danger]")

def git_buddy_ai():
    """Natural language Git assistant powered by AI."""
    console.print("\n[bold yellow]Natural Language Git Assistant (AI):[/bold yellow]")
    goal = typer.prompt("Describe in plain English what you want to do with Git").strip()
    if not goal:
        return
        
    code, status_out = run_git_command(["status", "--short"])
    code, branch_out = run_git_command(["branch", "--show-current"])
    
    prompt = (
        "You are an expert Git CLI assistant. The user wants to achieve this goal in their git repository:\n"
        f"Goal: \"{goal}\"\n\n"
        "Active Repo Context:\n"
        f"- Current Branch: {branch_out}\n"
        f"- Uncommitted Changes status:\n{status_out}\n\n"
        "Your task is to compile a sequence of git shell commands to achieve the user's goal. "
        "Output a valid JSON object with two fields:\n"
        "1. \"explanation\": a brief description of what these commands do.\n"
        "2. \"commands\": a list of strings/arrays, where each entry is a single git command representation. E.g. [\"checkout\", \"-b\", \"dev\"] or [\"commit\", \"-m\", \"msg\"].\n"
        "Keep the commands safe, clean, and minimal. Do not write arbitrary code, only git commands. "
        "Format as plain JSON (no markdown block, no extra characters, just the raw JSON)."
    )
    
    with console.status("[accent]Consulting AI for Git commands...[/accent]"):
        response = query_ai(prompt)
        
    try:
        import json
        cleaned_response = response.strip()
        if cleaned_response.startswith("```json"):
            cleaned_response = cleaned_response.split("```json", 1)[1]
        if cleaned_response.endswith("```"):
            cleaned_response = cleaned_response.rsplit("```", 1)[0]
        cleaned_response = cleaned_response.strip()
        
        data = json.loads(cleaned_response)
        explanation = data.get("explanation", "")
        commands = data.get("commands", [])
        
        if not commands:
            console.print("[warning]No git commands were generated by the AI for this goal.[/warning]")
            return
            
        console.print(f"\n[bold green]Proposed Action Plan:[/bold green]")
        console.print(f"[dim]{explanation}[/dim]\n")
        
        full_cmds = []
        for cmd_args in commands:
            if isinstance(cmd_args, list):
                full_cmds.append("git " + " ".join(cmd_args))
            elif isinstance(cmd_args, str):
                full_cmds.append(f"git {cmd_args}" if not cmd_args.startswith("git ") else cmd_args)
                
        for cmd in full_cmds:
            console.print(f"  [bold cyan]> {cmd}[/bold cyan]")
            
        confirm = typer.prompt("Would you like to execute these commands now? [y/N]", default="n").strip().lower()
        if confirm == "y":
            for cmd_args in commands:
                if isinstance(cmd_args, str):
                    import shlex
                    if cmd_args.startswith("git "):
                        cmd_args = cmd_args[4:]
                    args = shlex.split(cmd_args)
                else:
                    args = cmd_args
                    
                console.print(f"\nRunning: [bold]> git {' '.join(args)}[/bold]")
                code, out = run_git_command(args)
                if code == 0:
                    if out:
                        console.print(out)
                    console.print("[success]Success![/success]")
                else:
                    console.print(f"[danger]Failed (exit code {code}): {out}[/danger]")
                    break
            add_xp("git_ai_assist", 20)
        else:
            console.print("[info]Aborted command execution.[/info]")
            
    except Exception as e:
        console.print(f"[danger]Failed to parse AI response: {e}[/danger]")
        console.print(f"Raw response: {response}")

@app.command("buddy")
def buddy():
    """
    Launch the interactive Git Buddy console assistant.
    """
    if not is_git_repo():
        console.print("[danger]Error: Not a git repository.[/danger]")
        if typer.confirm("Would you like to initialize a git repository in this directory?"):
            code, out = run_git_command(["init"])
            if code == 0:
                console.print("[success]Initialized empty Git repository![/success]")
            else:
                console.print(f"[danger]Failed to initialize: {out}[/danger]")
                raise typer.Exit(1)
        else:
            raise typer.Exit(1)
            
    welcome = (
        "🤖 [bold info]Harshal Git Buddy[/bold info]\n"
        "[dim]Your interactive companion for Git version control and conflict resolving.[/dim]\n"
        "[muted]Translate natural language goals to git actions or run guided workflows.[/muted]"
    )
    console.print(Panel(welcome, border_style="info"))
    
    while True:
        console.print("\n[bold cyan]Git Buddy Actions Menu:[/bold cyan]")
        console.print("  [1] Interactive Add/Stage files")
        console.print("  [2] Smart Commit (AI draft conventional commit)")
        console.print("  [3] Backdated Commit (commit in the past)")
        console.print("  [4] Visual Branch List & Checkout")
        console.print("  [5] Safe/Force Reset helper (soft vs. hard)")
        console.print("  [6] Merge Conflict Resolver")
        console.print("  [7] Natural Language Git Assistant (AI)")
        console.print("  [8] Explain recent changes / diffs")
        console.print("  [0/q/exit] Exit Git Buddy")
        
        choice = typer.prompt("Select an option", default="0").lower().strip()
        
        if choice in ("0", "q", "exit"):
            console.print("[info]Goodbye from Git Buddy![/info]")
            break
        elif choice == "1":
            git_buddy_add()
        elif choice == "2":
            smart_commit()
        elif choice == "3":
            git_buddy_backdate()
        elif choice == "4":
            git_buddy_branches()
        elif choice == "5":
            git_buddy_reset()
        elif choice == "6":
            git_buddy_conflicts()
        elif choice == "7":
            git_buddy_ai()
        elif choice == "8":
            explain()
        else:
            console.print("[warning]Invalid option. Please choose 0-8.[/warning]")

@app.callback(invoke_without_command=True)
def git_callback(ctx: typer.Context):
    """Git-centric helper tools. Run without arguments for the interactive Git Buddy."""
    if ctx.invoked_subcommand is None:
        buddy()
