import os
import sys
import re
import subprocess
import typer
import platform
from pathlib import Path
from rich.panel import Panel
from rich.syntax import Syntax
from harshal.core.console import console
from harshal.core.config import ConfigManager

app = typer.Typer(help="Advanced agent actions and automation")

def get_binary_path() -> str:
    """Get path to the compiled rebranded harshal binary based on platform/architecture."""
    # Get platform
    if sys.platform == "win32":
        plat = "windows"
        ext = ".exe"
    elif sys.platform == "darwin":
        plat = "darwin"
        ext = ""
    else:
        plat = "linux"
        ext = ""
        
    # Get arch
    machine = platform.machine().lower()
    if "arm" in machine or "aarch64" in machine:
        arch = "arm64"
    else:
        arch = "x64"
        
    binary_dir_name = f"harshal-{plat}-{arch}"
    
    # Locate relative to package directory
    current_dir = Path(__file__).parent.parent
    local_path = (
        current_dir 
        / "opencode_agent" 
        / "packages" 
        / "harshal" 
        / "dist" 
        / binary_dir_name 
        / "bin" 
        / f"harshal{ext}"
    )
    
    return str(local_path.resolve())

def get_subprocess_env(config_manager: ConfigManager) -> dict:
    """Prepare environment variables from ConfigManager to pass to the agent process."""
    env = os.environ.copy()
    
    provider = config_manager.get("ai.provider", "")
    api_key = config_manager.get("ai.api_key", "")
    endpoint = config_manager.get("ai.endpoint", "")
    
    if api_key:
        provider_lower = provider.lower()
        if "gemini" in provider_lower or "google" in provider_lower:
            env["GEMINI_API_KEY"] = api_key
            env["GOOGLE_GENERATIVE_AI_API_KEY"] = api_key
        elif "openai" in provider_lower:
            env["OPENAI_API_KEY"] = api_key
            if endpoint:
                env["OPENAI_BASE_URL"] = endpoint
        elif "anthropic" in provider_lower:
            env["ANTHROPIC_API_KEY"] = api_key
        elif "groq" in provider_lower:
            env["GROQ_API_KEY"] = api_key
            
    return env

def execute_binary(args: list[str]) -> None:
    """Execute the compiled rebranded agent binary with given arguments."""
    binary_path = get_binary_path()
    if not os.path.exists(binary_path):
        console.print(
            f"[bold red]Error:[/bold red] Rebranded agent binary not found at:\n"
            f"[dim]{binary_path}[/dim]\n\n"
            f"Please run the build command inside the opencode_agent directory first."
        )
        raise typer.Exit(code=1)
        
    config_manager = ConfigManager()
    env = get_subprocess_env(config_manager)
    
    try:
        subprocess.run([binary_path] + args, env=env)
    except KeyboardInterrupt:
        console.print("\n[bold yellow]Agent session ended. 🤖[/bold yellow]")

@app.callback(invoke_without_command=True)
def main(ctx: typer.Context):
    """
    Advanced agent actions and automation. Runs the interactive TUI if no subcommand is given.
    """
    if ctx.invoked_subcommand is None:
        execute_binary([])

@app.command("chat")
def chat_cmd():
    """Start the interactive rebranded Harshal TUI workspace."""
    execute_binary([])

@app.command("run")
def run_cmd(
    goal: str = typer.Argument(..., help="The goal you want the Harshal agent to achieve (e.g. 'find all log files')")
):
    """Run the Harshal agent headlessly with a specific goal/message."""
    execute_binary(["run", goal])

@app.command("web")
def web_cmd():
    """Start the Harshal server and open the web browser interface."""
    execute_binary(["web"])

@app.command("mcp")
def mcp_cmd(
    mcp_args: list[str] = typer.Argument(None, help="Additional arguments for the MCP command (e.g. 'list')")
):
    """Manage Model Context Protocol (MCP) server integrations."""
    execute_binary(["mcp"] + (mcp_args or []))

@app.command("serve")
def serve_cmd():
    """Start a headless Harshal server to accept ACP clients."""
    execute_binary(["serve"])

@app.command("stats")
def stats_cmd():
    """Show AI provider token usage and cost statistics."""
    execute_binary(["stats"])

@app.command("providers")
def providers_cmd():
    """Manage AI provider credentials and configure APIs directly."""
    execute_binary(["providers"])

@app.command("db")
def db_cmd(
    db_args: list[str] = typer.Argument(None, help="Arguments for the database command")
):
    """Manage the agent session database and run migrations."""
    execute_binary(["db"] + (db_args or []))

@app.command("github")
def github_cmd(
    github_args: list[str] = typer.Argument(None, help="Arguments for the github integration command")
):
    """Manage GitHub agent automation."""
    execute_binary(["github"] + (github_args or []))

@app.command("automate")
def automate_cmd(desc: str = typer.Argument(..., help="Description of what you want to automate")):
    """Generate a shell script to automate a task, preview it, and run or save it."""
    os_name = "Windows PowerShell" if sys.platform == "win32" else "Bash"
    from harshal.core.ai import query_ai
    from harshal.core.database import add_xp
    
    prompt = (
        f"Write a fully working single {os_name} script to automate: '{desc}'. "
        "Do not include any chat formatting. "
        "Just output the code within standard markdown code block backticks with the language tag. "
        "Keep the code clean, robust, and add helpful comments."
    )
    
    with console.status("[accent]Writing automation script...[/accent]"):
        code_resp = query_ai(prompt)
        
    # Extract code block
    code_match = re.search(r"```(?:\w+)?\n(.*?)```", code_resp, re.DOTALL)
    script_code = code_match.group(1).strip() if code_match else code_resp.strip()
    
    # Display the script with syntax highlighting
    lexer = "powershell" if sys.platform == "win32" else "bash"
    console.print("\n[bold]Generated Script Preview:[/bold]")
    console.print(Syntax(script_code, lexer, theme="monokai", line_numbers=True))
    console.print("")
    
    choice = typer.prompt("Select action: [r (run) / s (save) / c (cancel)]", default="c").lower()
    
    if choice == "r":
        # Save to temporary file and execute
        suffix = ".ps1" if sys.platform == "win32" else ".sh"
        temp_file = f"harshal_temp_auto{suffix}"
        
        try:
            with open(temp_file, "w", encoding="utf-8") as f:
                f.write(script_code)
                
            console.print(f"[accent]Executing automation script...[/accent]")
            
            # Use powershell on windows, bash/sh on Unix
            shell_executable = "powershell.exe" if sys.platform == "win32" else None
            
            if sys.platform == "win32":
                # Bypass execution policy temporarily for execution
                cmd = f"Set-ExecutionPolicy Bypass -Scope Process; .\\{temp_file}"
            else:
                os.chmod(temp_file, 0o755)
                cmd = f"./{temp_file}"
                
            res = subprocess.run(
                cmd,
                shell=True,
                text=True,
                capture_output=True,
                executable=shell_executable
            )
            code, stdout, stderr = res.returncode, res.stdout, res.stderr
                
            console.print(f"[bold]Exit Code: {code}[/bold]")
            if stdout:
                console.print(f"[success]STDOUT:[/success]\n{stdout}")
            if stderr:
                console.print(f"[danger]STDERR:[/danger]\n{stderr}")
                
            add_xp("executed_automation", 25)
        finally:
            if os.path.exists(temp_file):
                os.remove(temp_file)
                
    elif choice == "s":
        default_name = "automate.ps1" if sys.platform == "win32" else "automate.sh"
        filename = typer.prompt("Enter filename to save script as", default=default_name)
        
        try:
            with open(filename, "w", encoding="utf-8") as f:
                f.write(script_code)
            if sys.platform != "win32":
                os.chmod(filename, 0o755)
                
            console.print(f"[success]Script saved successfully to '{filename}'[/success]")
            add_xp("saved_automation", 15)
        except Exception as e:
            console.print(f"[danger]Failed to save script: {e}[/danger]")
    else:
        console.print("[info]Automation cancelled.[/info]")
