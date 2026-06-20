import sys
import platform
import typer
import socket
import shutil
import subprocess
from rich.panel import Panel
from rich.table import Table
from rich.markdown import Markdown
from harshal.core.console import console
from harshal.core.ai import query_ai
from harshal.core.database import add_xp

app = typer.Typer(help="System diagnostic commands")

def get_command_version(cmd: str) -> str:
    """Get the version string of a command-line tool if installed."""
    if not shutil.which(cmd):
        return "Not Installed"
    try:
        res = subprocess.run([cmd, "--version"], capture_output=True, text=True, timeout=1.0)
        if res.returncode == 0:
            return res.stdout.strip()
    except Exception:
        pass
    return "Unknown"

def format_bytes(n_bytes: int) -> str:
    """Format bytes into human-readable strings (KB, MB, GB, etc.)."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if n_bytes < 1024.0:
            return f"{n_bytes:.2f} {unit}"
        n_bytes /= 1024.0
    return f"{n_bytes:.2f} PB"

def get_progress_bar(percentage: float, width: int = 20) -> str:
    """Generate a textual progress bar."""
    import sys
    # Check if console encoding supports unicode block characters
    encoding = getattr(sys.stdout, "encoding", "") or "ascii"
    try:
        "█".encode(encoding)
        "░".encode(encoding)
        has_unicode = True
    except (UnicodeEncodeError, LookupError):
        has_unicode = False

    filled = int(round((percentage / 100) * width))
    empty = width - filled
    
    fill_char = "█" if has_unicode else "#"
    empty_char = "░" if has_unicode else "-"
    
    bar = fill_char * filled + empty_char * empty
    color = "green"
    if percentage > 85:
        color = "red"
    elif percentage > 60:
        color = "yellow"
    return f"[{color}]{bar}[/{color}] {percentage:.1f}%"

def get_cpu_model() -> str:
    """Tries to retrieve the exact CPU model name cross-platform."""
    import sys
    import subprocess
    import platform
    if sys.platform == "win32":
        try:
            import winreg
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
            name, _ = winreg.QueryValueEx(key, "ProcessorNameString")
            return name.strip()
        except Exception:
            pass
        try:
            res = subprocess.run(["wmic", "cpu", "get", "name"], capture_output=True, text=True)
            if res.returncode == 0 and res.stdout:
                lines = [l.strip() for l in res.stdout.split("\n") if l.strip()]
                if len(lines) > 1:
                    return lines[1]
        except Exception:
            pass
    elif sys.platform == "darwin":
        try:
            res = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True)
            if res.returncode == 0 and res.stdout:
                return res.stdout.strip()
        except Exception:
            pass
    elif sys.platform == "linux":
        try:
            with open("/proc/cpuinfo", "r") as f:
                for line in f:
                    if "model name" in line:
                        return line.split(":", 1)[1].strip()
        except Exception:
            pass
    return platform.processor() or "Unknown CPU"

def get_gpu_info() -> str:
    """Tries to retrieve GPU name and driver version in a cross-platform way."""
    import sys
    import subprocess
    import shutil

    # 1. Try nvidia-smi if nvidia GPU is present
    if shutil.which("nvidia-smi"):
        try:
            # Run nvidia-smi query
            res = subprocess.run(
                ["nvidia-smi", "--query-gpu=gpu_name,driver_version", "--format=csv,noheader,nounits"],
                capture_output=True,
                text=True
            )
            if res.returncode == 0 and res.stdout.strip():
                lines = res.stdout.strip().split("\n")
                gpus = []
                for line in lines:
                    parts = line.split(",")
                    name = parts[0].strip()
                    driver = parts[1].strip() if len(parts) > 1 else "Unknown"
                    gpus.append(f"{name} (Driver: {driver})")
                return ", ".join(gpus)
        except Exception:
            pass

    # 2. Platform-specific fallbacks
    if sys.platform == "win32":
        try:
            res = subprocess.run(
                ["wmic", "path", "win32_VideoController", "get", "name,DriverVersion", "/format:csv"],
                capture_output=True,
                text=True
            )
            if res.returncode == 0 and res.stdout.strip():
                lines = [line.strip() for line in res.stdout.strip().split("\n") if line.strip()]
                gpus = []
                for line in lines[1:]:  # skip header
                    parts = line.split(",")
                    if len(parts) >= 3:
                        name = parts[2].strip()
                        driver = parts[1].strip()
                        if name and name.lower() != "name":
                            gpus.append(f"{name} (Driver: {driver})")
                if gpus:
                    return ", ".join(gpus)
        except Exception:
            pass
            
        try:
            cmd = "Get-CimInstance Win32_VideoController | Select-Object Name, DriverVersion | ConvertTo-Json"
            res = subprocess.run(
                ["powershell.exe", "-Command", cmd],
                capture_output=True,
                text=True
            )
            if res.returncode == 0 and res.stdout.strip():
                import json
                data = json.loads(res.stdout.strip())
                if isinstance(data, dict):
                    return f"{data.get('Name')} (Driver: {data.get('DriverVersion')})"
                elif isinstance(data, list):
                    return ", ".join([f"{item.get('Name')} (Driver: {item.get('DriverVersion')})" for item in data if item.get('Name')])
        except Exception:
            pass

    elif sys.platform == "darwin":
        try:
            res = subprocess.run(
                ["system_profiler", "SPDisplaysDataType"],
                capture_output=True,
                text=True
            )
            if res.returncode == 0 and res.stdout:
                gpus = []
                for line in res.stdout.split("\n"):
                    if "Chipset Model:" in line:
                        gpus.append(line.split("Chipset Model:", 1)[1].strip())
                if gpus:
                    return ", ".join(gpus)
        except Exception:
            pass

    elif sys.platform == "linux":
        try:
            res = subprocess.run(
                ["lshw", "-C", "display"],
                capture_output=True,
                text=True
            )
            if res.returncode == 0 and res.stdout:
                gpus = []
                for line in res.stdout.split("\n"):
                    if "product:" in line:
                        gpus.append(line.split("product:", 1)[1].strip())
                if gpus:
                    return ", ".join(gpus)
        except Exception:
            pass
            
        try:
            res = subprocess.run(
                ["lspci"],
                capture_output=True,
                text=True
            )
            if res.returncode == 0 and res.stdout:
                gpus = []
                for line in res.stdout.split("\n"):
                    if "VGA compatible controller" in line or "3D controller" in line:
                        parts = line.split(" controller:", 1)
                        if len(parts) > 1:
                            gpus.append(parts[1].strip())
                        else:
                            gpus.append(line.split(": ", 1)[-1].strip())
                if gpus:
                    return ", ".join(gpus)
        except Exception:
            pass

    return "No dedicated GPU detected or drivers not queried"

@app.callback(invoke_without_command=True)
def system(
    ctx: typer.Context,
    analyze: bool = typer.Option(False, "--analyze", "-a", help="Run AI analysis on system specs and health status")
):
    """Display a system diagnostic dashboard and optionally perform AI health analysis."""
    if ctx.invoked_subcommand is not None:
        return

    # Check for psutil
    psutil_available = True
    try:
        import psutil
    except ImportError:
        psutil_available = False

    console.print("[accent]Gathering advanced system metrics...[/accent]")
    
    # Advanced metadata specs
    os_name = f"{platform.system()} {platform.release()}"
    os_kernel = platform.version()
    arch = platform.machine()
    python_ver = sys.version.split()[0]
    cpu_model = get_cpu_model()
    gpu_info = get_gpu_info()
    
    hostname = socket.gethostname()
    try:
        local_ip = socket.gethostbyname(hostname)
    except Exception:
        local_ip = "Unknown"
        
    bun_ver = get_command_version("bun").lstrip('v')
    node_ver = get_command_version("node").lstrip('v')

    if not psutil_available:
        console.print("[warning]Note: Install 'psutil' to see real-time hardware usage details: `pip install \"harshal[system]\"`[/warning]")
        
        # Build fallback dashboard
        table = Table(title="System Information", border_style="blue")
        table.add_column("Specification", style="cyan")
        table.add_column("Details", style="magenta")
        table.add_row("Operating System", os_name)
        table.add_row("Kernel Version", os_kernel)
        table.add_row("Architecture", arch)
        table.add_row("CPU Model", cpu_model)
        table.add_row("GPU & Driver", gpu_info)
        table.add_row("Hostname / IP", f"{hostname} / {local_ip}")
        table.add_row("Python Version", python_ver)
        table.add_row("Node.js Version", node_ver)
        table.add_row("Bun Version", bun_ver)
        table.add_row("Status", "psutil not installed; real-time stats unavailable")
        
        console.print(table)
        
        if analyze:
            ai_prompt = (
                f"I am on {os_name} running kernel {os_kernel} ({arch}) with CPU: {cpu_model} and GPU: {gpu_info}. "
                f"Give me a detailed developer-oriented system performance analysis report. Write in markdown."
            )
            # Check if console encoding supports unicode emojis
            try:
                "🤖🎉".encode(getattr(sys.stdout, "encoding", "") or "ascii")
                robot_emoji = "🤖"
            except (UnicodeEncodeError, LookupError):
                robot_emoji = "[AI]"
            
            with console.status("[accent]Analyzing system specifications...[/accent]"):
                ai_tips = query_ai(ai_prompt)
            console.print(f"\n[bold yellow]{robot_emoji} AI System Analysis & Recommendations:[/bold yellow]")
            try:
                console.print(Markdown(ai_tips))
            except Exception:
                encoding = getattr(sys.stdout, "encoding", "") or "ascii"
                cleaned = ai_tips.encode(encoding, errors="replace").decode(encoding)
                console.print(cleaned, markup=False)
        return

    try:
        # CPU
        cpu_percent = psutil.cpu_percent(interval=0.5)
        cpu_count_logical = psutil.cpu_count(logical=True)
        cpu_count_physical = psutil.cpu_count(logical=False) or "N/A"
        
        # Memory
        mem = psutil.virtual_memory()
        mem_percent = mem.percent
        mem_used = mem.used
        
        # Disk
        disk = psutil.disk_usage('/')
        disk_percent = disk.percent
        
        # Network
        net_io = psutil.net_io_counters()
        net_sent = net_io.bytes_sent
        net_recv = net_io.bytes_recv
        
        # Check if console encoding supports ↑↓
        try:
            "↑↓".encode(getattr(sys.stdout, "encoding", "") or "ascii")
            net_icon = "↑↓"
        except (UnicodeEncodeError, LookupError):
            net_icon = "^v"
        
        # Build dashboard
        table = Table(title=f"System Diagnostic Dashboard ({os_name} - {arch})", border_style="blue", show_header=True)
        table.add_column("Metric", style="cyan", width=25)
        table.add_column("Visual", width=30)
        table.add_column("Details", style="magenta")
        
        table.add_row("CPU Usage", get_progress_bar(cpu_percent), f"{cpu_percent:.1f}% ({cpu_count_logical} Cores, {cpu_model})")
        table.add_row("Memory Usage", get_progress_bar(mem_percent), f"{format_bytes(mem_used)} / {format_bytes(mem.total)} ({mem_percent:.1f}%)")
        table.add_row("Disk Usage (Root /)", get_progress_bar(disk_percent), f"{format_bytes(disk.used)} / {format_bytes(disk.total)} ({disk_percent:.1f}%)")
        table.add_row("Network Traffic", f"[green]{net_icon}[/green]", f"Sent: {format_bytes(net_sent)} | Recv: {format_bytes(net_recv)}")
        
        # System Hardware Specs table
        specs_table = Table(title="Hardware Specs & Environment", border_style="cyan", show_header=True)
        specs_table.add_column("Specification", style="cyan")
        specs_table.add_column("Details", style="green")
        specs_table.add_row("OS Release", os_name)
        specs_table.add_row("Kernel Build", os_kernel)
        specs_table.add_row("CPU Model", cpu_model)
        specs_table.add_row("GPU / Driver Details", gpu_info)
        specs_table.add_row("Hostname / Local IP", f"{hostname} / {local_ip}")
        specs_table.add_row("Python Runtime", f"v{python_ver}")
        specs_table.add_row("Node.js Runtime", f"v{node_ver}" if node_ver != "Not Installed" else "Not Installed")
        specs_table.add_row("Bun Runtime", f"v{bun_ver}" if bun_ver != "Not Installed" else "Not Installed")
        
        # Calculate and add uptime
        import time
        try:
            boot_time = psutil.boot_time()
            uptime_seconds = time.time() - boot_time
            days = int(uptime_seconds // 86400)
            hours = int((uptime_seconds % 86400) // 3600)
            minutes = int((uptime_seconds % 3600) // 60)
            uptime_str = f"{days}d {hours}h {minutes}m"
            specs_table.add_row("System Uptime", uptime_str)
        except Exception:
            pass
            
        console.print(table)
        console.print()
        console.print(specs_table)
        
        if analyze:
            # Query AI for diagnostic analysis
            ai_prompt = (
                f"Perform a developer system performance and resource health analysis on the following specs:\n"
                f"- OS: {os_name} (Kernel: {os_kernel})\n"
                f"- CPU: {cpu_model} ({cpu_percent}% current load)\n"
                f"- Memory: {format_bytes(mem_used)} of {format_bytes(mem.total)} used ({mem_percent}%)\n"
                f"- Disk: {format_bytes(disk.used)} of {format_bytes(disk.total)} used ({disk_percent}%)\n"
                f"- GPU: {gpu_info}\n"
                f"Output a professional, developer-focused optimization report in markdown (identify bottlenecks, drivers, kernel notes, cleanups)."
            )
            with console.status("[accent]Running AI diagnostics on resource load...[/accent]"):
                ai_tips = query_ai(ai_prompt)
                
            # Check if console encoding supports unicode emojis
            try:
                "🤖🎉".encode(getattr(sys.stdout, "encoding", "") or "ascii")
                robot_emoji = "🤖"
                party_emoji = "🎉"
            except (UnicodeEncodeError, LookupError):
                robot_emoji = "[AI]"
                party_emoji = "[OK]"

            console.print(f"\n[bold yellow]{robot_emoji} AI System Analysis & Recommendations:[/bold yellow]")
            try:
                console.print(Markdown(ai_tips))
            except Exception:
                encoding = getattr(sys.stdout, "encoding", "") or "ascii"
                cleaned = ai_tips.encode(encoding, errors="replace").decode(encoding)
                console.print(cleaned, markup=False)
            
            # Log action and award XP
            xp_res = add_xp("system_diagnostic", 15)
            console.print(f"\n[success]+15 XP[/success] (Level {xp_res['new_level']} | {xp_res['xp']}/{xp_res['xp_needed']} XP)")
            if xp_res['leveled_up']:
                console.print(f"[highlight]{party_emoji} LEVEL UP! You reached level {xp_res['new_level']}! {party_emoji}[/highlight]")

    except Exception as e:
        console.print(f"[danger]Failed to read system metrics: {e}[/danger]")

@app.command("analyze")
def systema():
    """
    Direct shortcut to run AI system health and performance analysis.
    """
    # Call standard system function passing analyze=True
    # Mocking typer context for standard callback execution
    class MockContext:
        invoked_subcommand = None
    system(ctx=MockContext(), analyze=True)
