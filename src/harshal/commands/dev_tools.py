import os
import re
import sys
import urllib.request
import typer
from rich.panel import Panel
from rich.markdown import Markdown
from rich.syntax import Syntax
from harshal.core.console import console
from harshal.core.ai import query_ai
from harshal.core.database import add_xp

app = typer.Typer(help="Developer workflow, helper, and diagnostic tools")

def get_history_file_path() -> str | None:
    """Find the shell history file based on OS and shell settings."""
    home = os.path.expanduser("~")
    
    if sys.platform == "win32":
        # PowerShell PSReadLine history
        path = os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "PowerShell", "PSReadLine", "ConsoleHost_history.txt")
        if os.path.exists(path):
            return path
        return None
    else:
        # macOS/Linux
        shell = os.environ.get("SHELL", "")
        if "zsh" in shell:
            path = os.path.join(home, ".zsh_history")
            if os.path.exists(path):
                return path
        path = os.path.join(home, ".bash_history")
        if os.path.exists(path):
            return path
            
    return None

def read_last_history_lines(count: int = 50) -> list[str]:
    """Read last N commands from the shell history file."""
    path = get_history_file_path()
    if not path:
        return []
        
    commands = []
    try:
        # Some shell histories have encoding issues, use latin-1 or utf-8 with replacement
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            lines = f.readlines()
            
        # Select last lines
        for line in reversed(lines):
            line = line.strip()
            if not line:
                continue
            
            # Clean ZSH history formatting which is like: ': 1622432422:0;cmd'
            if line.startswith(":") and ";" in line:
                parts = line.split(";", 1)
                if len(parts) > 1:
                    line = parts[1]
                    
            if line and line not in commands:
                commands.append(line)
                if len(commands) >= count:
                    break
    except Exception:
        pass
        
    return list(reversed(commands))

@app.command()
def oops():
    """Analyze the last run command and explain the error with a fix."""
    history = read_last_history_lines(5)
    
    if not history:
        console.print("[warning]Could not locate shell history. Please make sure history is enabled or supported.[/warning]")
        last_cmd = typer.prompt("Enter the command that failed")
    else:
        # The last command might be 'harshal oops' itself or the failed command before it
        last_cmd = history[-1]
        if "harshal" in last_cmd and len(history) > 1:
            last_cmd = history[-2]
            
    console.print(f"Detected last command: [bold cyan]{last_cmd}[/bold cyan]")
    
    # Prompt for error output
    console.print("[info]Please paste the error output from the terminal (press Enter twice to submit):[/info]")
    error_lines = []
    while True:
        try:
            line = input()
            if line == "":
                # Check if we should stop
                if not error_lines or error_lines[-1] == "":
                    break
            error_lines.append(line)
        except EOFError:
            break
            
    error_output = "\n".join(error_lines).strip()
    
    prompt = (
        f"The developer ran this command: `{last_cmd}`\n"
        f"It failed with this output/error:\n{error_output or '(No output provided)'}\n\n"
        "Explain in 2-3 sentences why it failed. "
        "Then, write a Markdown code block containing the exact terminal command to fix it."
    )
    
    with console.status("[accent]Diagnosing the problem...[/accent]"):
        diagnosis = query_ai(prompt)
        
    console.print(Panel(Markdown(diagnosis), title="🔧 Harshal's Diagnosis & Fix", border_style="green"))
    add_xp("ran_oops", 10)

@app.command()
def vibecheck():
    """Analyze recent history for typos or git struggles and offer advice/stretches."""
    history = read_last_history_lines(30)
    
    # Let's count some bad commands or signs of struggle
    struggle_patterns = [
        r"^gti\b", r"^git status$", r"^git commit$", r"^cd\.\.$", r"^sl$", r"^cls$", r"^clear$",
        r"error", r"failed", r"install", r"pip install"
    ]
    
    struggle_count = 0
    if history:
        for cmd in history:
            for pattern in struggle_patterns:
                if re.search(pattern, cmd, re.IGNORECASE):
                    struggle_count += 1
                    
    history_str = "\n".join(history)
    prompt = (
        f"The user has run these commands recently:\n{history_str}\n\n"
        f"Struggle metric: {struggle_count}/30. "
        "Perform a developer 'vibe check'. If they seem frustrated, give a humorous motivational roast or joke, "
        "and suggest a specific, quick physical stretch or water/hydration break. Keep it short."
    )
    
    with console.status("[accent]Checking your vibes...[/accent]"):
        vibe = query_ai(prompt)
        
    console.print(Panel(vibe, title="🧘 Developer Vibe Check", border_style="magenta", expand=False))
    add_xp("checked_vibe", 10)

@app.command()
def cheat(topic: list[str] = typer.Argument(..., help="Cheatsheet topic keywords (e.g. c++ sort, btree, tar)")):
    """Fetch a syntax-highlighted cheat sheet with tables, complexity, and code snippets."""
    topic_query = " ".join(topic).strip()
    
    if "harshal" in topic_query.lower():
        # Custom local Harshal CLI cheatsheet
        from rich.table import Table
        from rich.panel import Panel
        
        table = Table(title="🤖 Harshal CLI Cheatsheet & Shortcuts", border_style="cyan", show_header=True)
        table.add_column("Command / Action", style="bold green", width=25)
        table.add_column("Description", style="white")
        table.add_column("Example Usage", style="cyan")
        
        table.add_row("harshal chat", "Start interactive AI session", "harshal chat")
        table.add_row("harshal ask <query>", "Query AI from terminal", "harshal ask 'how to sort list in Python'")
        table.add_row("harshal todo", "Manage tasks and checklists", "harshal todo add 'Implement btree' --high")
        table.add_row("harshal notes", "Save markdown journaling logs", "harshal notes add 'Refactored safe'")
        table.add_row("harshal safe store", "Securely store a credential", "harshal safe store --name 'Github token'")
        table.add_row("harshal safe get <name>", "Retrieve a credential to clipboard", "harshal safe get 'Github token'")
        table.add_row("harshal dev oops", "Diagnose and fix last failed command", "harshal oops")
        table.add_row("harshal dev vibecheck", "Scan shell history and check vibes", "harshal vibecheck")
        table.add_row("harshal creative quiz", "Take an AI-generated coding trivia quiz", "harshal creative quiz")
        table.add_row("harshal creative meme", "Fetch and render a coding meme in terminal", "harshal creative meme")
        
        console.print()
        console.print(Panel(
            "[bold primary]💡 Harshal Local Command Guide[/bold primary]\n"
            "Use these built-in productivity tools directly in your daily development workflow.",
            border_style="primary"
        ))
        console.print(table)
        console.print()
        add_xp("viewed_cheat", 5)
        return
        
    prompt = (
        f"Generate a professional, beautiful programming cheatsheet for '{topic_query}' in GitHub-Flavored Markdown.\n"
        "Please include the following sections:\n"
        "1. **Summary & Overview**: A concise explanation of the topic, its purpose, and typical use cases.\n"
        "2. **Complexity Analysis**: A markdown table comparing time complexity (Best, Average, Worst) and space complexity of common operations.\n"
        "3. **Key Operations / Common API Methods**: A markdown table of essential methods, signatures, and brief descriptions of their behaviors.\n"
        "4. **Production-Grade Code Examples**: Syntactically correct, well-commented code snippets demonstrating how to implement or use the topic in practice.\n"
        "5. **Best Practices, Gotchas & Related Tools**: Bullet points explaining common pitfalls, optimizations, and related tools or libraries to use."
    )
    
    with console.status(f"[accent]Generating AI cheatsheet for {topic_query}...[/accent]"):
        try:
            cheatsheet = query_ai(prompt)
            console.print()
            console.print(Markdown(cheatsheet))
            console.print()
            add_xp("viewed_cheat", 15)
        except Exception as e:
            console.print(f"[danger]Error generating cheatsheet: {e}[/danger]")

@app.command()
def regex(description: str = typer.Argument(..., help="Description of what the regex should match")):
    """Generate a regex pattern with explanations and test it interactively."""
    prompt = (
        f"Generate a regular expression for: '{description}'.\n"
        "Return the response in this exact format:\n"
        "Regex: `[pattern]`\n"
        "Explanation:\n"
        "[bulleted explanation of how it works]\n"
        "Examples:\n"
        "- Match: [example match]\n"
        "- Non-Match: [example non-match]"
    )
    
    with console.status("[accent]Generating regex...[/accent]"):
        result = query_ai(prompt)
        
    console.print(Panel(result, title="🧩 Generated Regex", border_style="cyan"))
    
    # Try to extract the regex pattern to let them test it
    pattern_match = re.search(r"Regex:\s*`([^`]+)`", result)
    if pattern_match:
        pattern = pattern_match.group(1)
        console.print(f"\n[bold green]Interactive Regex Tester[/bold green] (Pattern: `[cyan]{pattern}[/cyan]`)")
        console.print("Type strings below to test them against the regex (type 'exit' or press Enter to stop):\n")
        
        try:
            compiled = re.compile(pattern)
            while True:
                test_str = input("Test string > ").strip()
                if not test_str or test_str.lower() == "exit":
                    break
                if compiled.search(test_str):
                    console.print("  [success]✓ Matches![/success]")
                else:
                    console.print("  [danger]✗ No match[/danger]")
        except Exception as e:
            console.print(f"[warning]Could not run interactive tester on this pattern: {e}[/warning]")
            
    add_xp("generated_regex", 10)

@app.command("codegraph")
def codegraph(
    path: str = typer.Argument(".", help="Path to the codebase to graph"),
    deep: bool = typer.Option(False, "--deep", "-d", help="Run in deep analysis mode")
):
    """Generate a structure graph of the codebase using graphifyy for AI coding agents."""
    import shutil
    import subprocess
    import sys
    from pathlib import Path
    
    console.print("[bold cyan]📊 Harshal Codebase Graph Generator[/bold cyan]")
    
    # 1. Check if graphify is installed
    graphify_bin = shutil.which("graphify")
    if not graphify_bin:
        console.print("[warning]graphify CLI tool not found. Installing 'graphifyy' package...[/warning]")
        try:
            # Install package
            subprocess.run([sys.executable, "-m", "pip", "install", "graphifyy"], check=True)
            console.print("[success]✓ Installed graphifyy successfully![/success]")
            
            # Run graphify install
            subprocess.run([sys.executable, "-m", "graphify", "install"], check=True)
            console.print("[success]✓ Registered graphify integrations.[/success]")
            graphify_bin = shutil.which("graphify") or f"{sys.executable} -m graphify"
        except Exception as e:
            console.print(f"[danger]Failed to install/configure graphifyy: {e}[/danger]")
            console.print("[info]Falling back to manual codebase map generation...[/info]")
            graphify_bin = None
            
    # 2. Build the graph if tool is available
    if graphify_bin:
        console.print(f"[accent]Building knowledge graph for '{path}'...[/accent]")
        cmd = [graphify_bin, "."]
        if deep:
            cmd.append("--deep")
        use_shell = isinstance(graphify_bin, str) and " " in graphify_bin
        try:
            subprocess.run(cmd if not use_shell else f"{graphify_bin} .", shell=use_shell, check=True)
            console.print("[success]✓ Successfully generated codebase knowledge graph![/success]")
            console.print("[info]Outputs saved to 'graphify-out/' directory:[/info]")
            console.print("  - [bold green]graph.html[/bold green]: Interactive visual graph of your codebase (open in browser to see it!)")
            console.print("  - [bold green]GRAPH_REPORT.md[/bold green]: Structured components & dependencies analysis")
            console.print("  - [bold green]graph.json[/bold green]: Structural index parsed for AI coding agents")
        except Exception as e:
            console.print(f"[warning]Failed to execute graphify build: {e}[/warning]")
            
    # 3. Generate CODEBASE_MAP.md for AI coding agents
    console.print("\n[accent]Generating CODEBASE_MAP.md for AI Coding Agents...[/accent]")
    target_dir = Path(path).resolve()
    map_file = target_dir / "CODEBASE_MAP.md"
    
    # Get project name
    proj_name = target_dir.name
    pyproj = target_dir / "pyproject.toml"
    if pyproj.exists():
        try:
            for line in pyproj.read_text(encoding="utf-8").splitlines():
                if line.strip().startswith("name ="):
                    proj_name = line.split("=")[1].strip().replace('"', '').replace("'", "")
                    break
        except Exception:
            pass
            
    # Walk directory to build a tree
    def get_dir_tree(dir_path: Path, prefix="", depth=0, max_depth=3) -> str:
        if depth >= max_depth:
            return ""
        tree_lines = []
        try:
            items = sorted(list(dir_path.iterdir()), key=lambda x: (not x.is_dir(), x.name.lower()))
        except Exception:
            return ""
            
        ignore_dirs = {".git", "node_modules", "__pycache__", "build", "dist", ".egg-info", "graphify-out", ".gemini", ".agents"}
        filtered_items = [i for i in items if i.name not in ignore_dirs and not i.name.startswith(".")]
        
        for idx, item in enumerate(filtered_items):
            is_last = (idx == len(filtered_items) - 1)
            connector = "└── " if is_last else "├── "
            tree_lines.append(f"{prefix}{connector}{item.name}/" if item.is_dir() else f"{prefix}{connector}{item.name}")
            if item.is_dir():
                next_prefix = prefix + ("    " if is_last else "│   ")
                subtree = get_dir_tree(item, next_prefix, depth + 1, max_depth)
                if subtree:
                    tree_lines.append(subtree)
        return "\n".join(tree_lines)
        
    dir_tree = get_dir_tree(target_dir)
    
    map_content = f"""# AI Agent Codebase Map - {proj_name}

Welcome, AI coding agent! This file acts as a structured map and guide to help you navigate and understand this repository quickly and efficiently.

## 📁 Repository Directory Structure

```text
{proj_name}/
{dir_tree}
```

## 📊 Codebase Knowledge Graph (Graphify)

A structural knowledge graph of this codebase has been generated in the `graphify-out/` directory.
If you are an agent supporting graph queries or MCP tools:
* **Interactive Visualization**: Open `graphify-out/graph.html` in a web browser to view call flows and structural dependencies.
* **Component Summary**: See `graphify-out/GRAPH_REPORT.md` for a summary of high-centrality classes, files, and functions.
* **Semantic Graph Data**: Read `graphify-out/graph.json` to load the parsed dependency nodes, edge calls, and package references.

## 🛠️ Key Components & Entry Points

* **Main Entry Point**: Inspect the scripts configured in `pyproject.toml` or the main runner files.
* **Source Directory**: The core source code lies in `src/` (or root level) containing command groups and core modules.
* **Configuration**: Check configuration schemas and project properties in `pyproject.toml` or custom configuration modules.

## 💡 Navigation Tips for AI Agents
1. Prioritize reading the call graph relationships in `graphify-out/graph.json` to find which components import or depend on each other.
2. Read `graphify-out/GRAPH_REPORT.md` first to locate any "god components" or complex architectural hotspots.
3. For specific APIs, search for definitions across files rather than reading entire subdirectories.
"""
    try:
        map_file.write_text(map_content, encoding="utf-8")
        console.print(f"[success]✓ Successfully generated AI Agent map file at [underline]{map_file.name}[/underline]![/success]")
        add_xp("generated_codegraph", 20)
    except Exception as e:
        console.print(f"[danger]Failed to save CODEBASE_MAP.md: {e}[/danger]")
