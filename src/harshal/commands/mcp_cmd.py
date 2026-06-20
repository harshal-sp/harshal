import json
import typer
from rich.table import Table
from rich.panel import Panel
from harshal.core.console import console
from harshal.core.mcp import MCPManager

app = typer.Typer(help="Manage and interact with Model Context Protocol (MCP) servers")

@app.command("list")
def list_servers():
    """
    List all configured and running MCP servers, along with their tools.
    """
    mcp_mgr = MCPManager()
    config = mcp_mgr.load_config()
    configured_servers = config.get("mcpServers", {})
    
    if not configured_servers:
        console.print(Panel(
            "[yellow]No MCP servers configured yet.[/yellow]\n\n"
            "Configure a server in [cyan]mcp_config.json[/cyan] or run [bold info]harshal mcp setup[/bold info].",
            title="MCP Servers",
            border_style="yellow"
        ))
        return
        
    console.print()
    console.print("[bold primary]🔌 Model Context Protocol (MCP) Servers[/bold primary]\n")
    
    # Start all configured servers temporarily to list their tools if they aren't already running
    # Note: in interactive REPL/chat sessions, they will stay running.
    was_running = len(mcp_mgr.sessions) > 0
    if not was_running:
        with console.status("[accent]Connecting to MCP servers and reading tools...[/accent]"):
            mcp_mgr.start_all()
            
    table = Table(border_style="cyan", show_header=True)
    table.add_column("Server Name", style="bold green")
    table.add_column("Status", style="bold")
    table.add_column("Exposed Tools", style="white")
    table.add_column("Command / Startup Configuration", style="dim")
    
    for name, s_config in configured_servers.items():
        is_active = name in mcp_mgr.sessions
        status_str = "[green]● Connected[/green]" if is_active else "[red]○ Offline / Error[/red]"
        
        tools_str = "None"
        if is_active:
            try:
                tools = mcp_mgr.sessions[name].list_tools()
                if tools:
                    tools_str = "\n".join([f"🛠️  {t['name']} - {t.get('description', '')[:50]}..." for t in tools])
            except Exception as e:
                tools_str = f"[danger]Error listing tools: {e}[/danger]"
                
        cmd_str = f"{s_config.get('command')} {' '.join(s_config.get('args', []))}"
        table.add_row(name, status_str, tools_str, cmd_str)
        
    console.print(table)
    console.print()
    
    # If they weren't running before, stop them to keep background clean
    if not was_running:
        mcp_mgr.stop_all()

@app.command("call")
def call_tool(
    tool_name: str = typer.Argument(..., help="Tagged tool name, e.g. mcp_weather_get_forecast"),
    arguments_json: str = typer.Argument("{}", help="Arguments as a JSON string")
):
    """
    Manually invoke an MCP tool.
    """
    mcp_mgr = MCPManager()
    
    try:
        args = json.loads(arguments_json)
    except json.JSONDecodeError:
        console.print("[danger]Error: arguments must be a valid JSON string.[/danger]")
        raise typer.Exit(1)
        
    with console.status(f"[accent]Executing MCP tool '{tool_name}'...[/accent]"):
        mcp_mgr.start_all()
        output = mcp_mgr.call_tool(tool_name, args)
        mcp_mgr.stop_all()
        
    console.print(Panel(
        output,
        title=f"Tool Output: {tool_name}",
        border_style="green"
    ))

@app.command("add")
def add_server(
    name: str = typer.Argument(..., help="Unique identifier name for this server"),
    command: str = typer.Argument(..., help="Startup executable, e.g. 'node' or 'python'"),
    args: str = typer.Option("", "--args", "-a", help="Space-separated arguments to pass to command")
):
    """
    Add a new MCP server to the configuration.
    """
    mcp_mgr = MCPManager()
    config = mcp_mgr.load_config()
    
    if "mcpServers" not in config:
        config["mcpServers"] = {}
        
    args_list = args.split() if args else []
    
    config["mcpServers"][name] = {
        "command": command,
        "args": args_list
    }
    
    mcp_mgr.save_config(config)
    console.print(f"[success]✓ Successfully configured MCP server '{name}'[/success]")
    console.print(f"File updated: [cyan]{mcp_mgr.config_path}[/cyan]")

@app.command("setup")
def setup_wizard():
    """
    Interactive wizard to manage configured MCP servers.
    """
    mcp_mgr = MCPManager()
    
    console.print(Panel(
        "⚡ [bold primary]Model Context Protocol (MCP) Setup Assistant[/bold primary]\n\n"
        "Configure custom developer tools, databases, or web API servers to extend "
        "the capabilities of your Harshal companion agent.",
        border_style="primary"
    ))
    
    while True:
        console.print("\n[bold]Select action:[/bold]")
        console.print("  [1] List configured servers")
        console.print("  [2] Add a new server")
        console.print("  [3] Remove an existing server")
        console.print("  [4] Exit setup")
        
        choice = typer.prompt("Select option [1-4]", default="4").strip()
        
        if choice == "1":
            config = mcp_mgr.load_config()
            servers = config.get("mcpServers", {})
            if not servers:
                console.print("[yellow]No servers configured.[/yellow]")
            else:
                for name, s_config in servers.items():
                    console.print(f"  • [bold green]{name}[/bold green]: {s_config.get('command')} {' '.join(s_config.get('args', []))}")
                    
        elif choice == "2":
            name = typer.prompt("Server Identifier (e.g. weather)").strip()
            if not name:
                continue
            cmd = typer.prompt("Command Executable (e.g. node, python, npx)").strip()
            if not cmd:
                continue
            args_str = typer.prompt("Command Arguments (separated by space, e.g. /path/to/server.js)", default="").strip()
            args_list = args_str.split() if args_str else []
            
            config = mcp_mgr.load_config()
            if "mcpServers" not in config:
                config["mcpServers"] = {}
            config["mcpServers"][name] = {
                "command": cmd,
                "args": args_list
            }
            mcp_mgr.save_config(config)
            console.print(f"[success]✓ Server '{name}' added successfully![/success]")
            
        elif choice == "3":
            config = mcp_mgr.load_config()
            servers = config.get("mcpServers", {})
            if not servers:
                console.print("[yellow]No servers to remove.[/yellow]")
                continue
                
            server_names = list(servers.keys())
            console.print("Configured servers:")
            for idx, sname in enumerate(server_names, 1):
                console.print(f"  [{idx}] {sname}")
                
            rm_idx = typer.prompt("Select server index to remove", default="").strip()
            try:
                rm_name = server_names[int(rm_idx) - 1]
                config["mcpServers"].pop(rm_name, None)
                mcp_mgr.save_config(config)
                console.print(f"[success]✓ Server '{rm_name}' removed successfully![/success]")
            except (ValueError, IndexError):
                console.print("[danger]Invalid selection.[/danger]")
                
        else:
            break
            
    console.print("[info]Setup completed.[/info]")
