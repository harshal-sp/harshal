import os
import sys
import shutil
import subprocess
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel

app = typer.Typer(help="Manage Docker containers with LazyDocker TUI")
console = Console()

DOCKER_INFO = """\
[bold cyan]What is LazyDocker?[/bold cyan]

LazyDocker is a terminal UI for Docker and Docker Compose by Jesse Duffield.
Manage all your containers, logs, and metrics in one window — no more juggling
terminal tabs or memorizing docker commands.

  - View container state at a glance
  - Stream container logs in real-time
  - ASCII graphs of CPU/memory usage
  - Restart, remove, rebuild containers
  - Attach shell to running containers
  - Prune images, volumes, containers
  - Custom commands support

[bold cyan]Learn more:[/bold cyan] https://github.com/jesseduffield/lazydocker
"""


def _find_lazydocker() -> str:
    """Find lazydocker executable in PATH."""
    ld = shutil.which("lazydocker")
    if ld:
        return ld
    # Common fallback locations
    for p in [
        __import__("pathlib").Path.home() / "go" / "bin" / "lazydocker",
        __import__("pathlib").Path.home() / ".local" / "bin" / "lazydocker",
    ]:
        if p.is_file():
            return str(p)
    return ""


def _find_docker() -> str:
    """Find docker executable in PATH."""
    return shutil.which("docker") or ""


def _detect_os() -> str:
    if sys.platform == "win32":
        return "Windows"
    elif sys.platform == "darwin":
        return "macOS"
    return "Linux"


def _try_install_lazydocker() -> bool:
    """Try to install LazyDocker using the best available package manager."""
    os_name = _detect_os()

    if os_name == "Windows":
        for cmd in [
            ["scoop", "install", "lazydocker"],
            ["choco", "install", "lazydocker", "-y"],
        ]:
            tool = cmd[0]
            if shutil.which(tool):
                console.print(f"[dim]Using {tool}...[/dim]")
                res = subprocess.run(cmd, capture_output=True, text=True)
                if res.returncode == 0:
                    console.print(f"[green]LazyDocker installed via {tool}.[/green]")
                    return True
                console.print(f"[yellow]{tool} failed, trying next...[/yellow]")

    elif os_name == "macOS":
        if shutil.which("brew"):
            console.print("[dim]Using Homebrew...[/dim]")
            res = subprocess.run(["brew", "install", "lazydocker"], capture_output=True, text=True)
            if res.returncode == 0:
                console.print("[green]LazyDocker installed via Homebrew.[/green]")
                return True

    else:
        # Try go install
        if shutil.which("go"):
            console.print("[dim]Using go install...[/dim]")
            res = subprocess.run(
                ["go", "install", "github.com/jesseduffield/lazydocker@latest"],
                capture_output=True, text=True
            )
            if res.returncode == 0:
                console.print("[green]LazyDocker installed via go install.[/green]")
                return True

        # Try package managers
        for cmds in [
            ["sudo", "apt-get", "install", "-y", "lazydocker"],
            ["yay", "-S", "--noconfirm", "lazydocker"],
        ]:
            tool = cmds[1] if len(cmds) > 1 else cmds[0]
            if shutil.which(tool) or (tool == "apt-get" and shutil.which("apt-get")):
                console.print(f"[dim]Using {tool}...[/dim]")
                res = subprocess.run(cmds, capture_output=True, text=True)
                if res.returncode == 0:
                    console.print(f"[green]LazyDocker installed via {tool}.[/green]")
                    return True

    # Binary download fallback
    return _download_lazydocker_binary()


def _download_lazydocker_binary() -> bool:
    """Download LazyDocker binary from GitHub releases."""
    import platform
    import tempfile
    try:
        import urllib.request
        import tarfile
    except ImportError:
        return False

    arch = platform.machine().lower()
    if arch in ("x86_64", "amd64"):
        arch = "x86_64"
    elif arch in ("aarch64", "arm64"):
        arch = "arm64"

    os_name = _detect_os().lower()
    if os_name == "linux":
        url = f"https://github.com/jesseduffield/lazydocker/releases/latest/download/lazydocker_{os_name}_{arch}.tar.gz"
    elif os_name == "macos":
        url = f"https://github.com/jesseduffield/lazydocker/releases/latest/download/lazydocker_Darwin_{arch}.tar.gz"
    else:
        return False

    try:
        console.print("[dim]Downloading LazyDocker binary...[/dim]")
        install_dir = __import__("pathlib").Path.home() / ".local" / "bin"
        install_dir.mkdir(parents=True, exist_ok=True)

        tmp_dir = Path(tempfile.gettempdir()) / "harshal_lazydocker"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        archive = tmp_dir / "lazydocker.tar.gz"

        urllib.request.urlretrieve(url, archive)

        with tarfile.open(archive) as tf:
            tf.extractall(tmp_dir)

        ld_bin = tmp_dir / "lazydocker"
        if ld_bin.exists():
            dest = install_dir / "lazydocker"
            shutil.copy2(ld_bin, dest)
            os.chmod(dest, 0o755)
            console.print(f"[green]LazyDocker installed to {dest}[/green]")
            return True
    except Exception as e:
        console.print(f"[yellow]Binary download failed: {e}[/yellow]")
    return False


def _get_install_commands() -> dict:
    """Return install commands keyed by OS."""
    return {
        "Windows (Scoop)": "scoop install lazydocker",
        "Windows (Chocolatey)": "choco install lazydocker",
        "macOS (Homebrew)": "brew install lazydocker",
        "Linux (Go)": "go install github.com/jesseduffield/lazydocker@latest",
        "Linux (Arch AUR)": "yay -S lazydocker",
        "Binary (all)": "curl https://raw.githubusercontent.com/jesseduffield/lazydocker/master/scripts/install_update_linux.sh | bash",
        "All platforms": "https://github.com/jesseduffield/lazydocker/releases",
    }


@app.callback(invoke_without_command=True)
def docker_callback(ctx: typer.Context):
    """Launch LazyDocker when no subcommand is given."""
    if ctx.invoked_subcommand is None:
        _do_launch_lazydocker()


def _do_launch_lazydocker():
    """Core logic for launching LazyDocker."""
    docker_path = _find_docker()
    if not docker_path:
        console.print("[red]Docker is not installed or not in PATH.[/red]")
        console.print("[dim]Install Docker: https://docs.docker.com/get-docker/[/dim]")
        return

    ld_path = _find_lazydocker()
    if not ld_path:
        console.print("[yellow]LazyDocker not found.[/yellow]")
        console.print("[cyan]Attempting auto-install...[/cyan]")
        if not _try_install_lazydocker():
            console.print("[red]Could not install LazyDocker. Install manually:[/red]")
            console.print("[dim]https://github.com/jesseduffield/lazydocker[/dim]")
            return
        ld_path = _find_lazydocker()
        if not ld_path:
            console.print("[red]LazyDocker installed but not in PATH. Restart your terminal.[/red]")
            return

    console.print("[cyan]Launching LazyDocker...[/cyan]")
    try:
        subprocess.run([ld_path])
    except KeyboardInterrupt:
        pass


@app.command("install")
def install_cmd(
    show: bool = typer.Option(False, "--show", "-s", help="Show install commands without installing")
):
    """Show what LazyDocker is and install it."""
    console.print(Panel(DOCKER_INFO, title="LazyDocker - Docker Management TUI", border_style="cyan", padding=(1, 2)))

    if show:
        console.print("[bold]Install LazyDocker manually:[/bold]\n")
        cmds = _get_install_commands()
        for label, cmd in cmds.items():
            console.print(f"  [cyan]{label}:[/cyan]")
            console.print(f"    [green]{cmd}[/green]")
        console.print()
        return

    if _find_lazydocker():
        console.print("[green]LazyDocker is already installed![/green]")
        try:
            res = subprocess.run([_find_lazydocker(), "--version"], capture_output=True, text=True, timeout=5)
            if res.stdout:
                console.print(f"[dim]{res.stdout.strip()}[/dim]")
        except Exception:
            pass
        console.print("[dim]Run: harshal docker[/dim]")
        return

    console.print(f"[cyan]Installing LazyDocker for {_detect_os()}...[/cyan]\n")
    if _try_install_lazydocker():
        ld = _find_lazydocker()
        if ld:
            console.print(f"\n[green]LazyDocker is ready![/green] Run: [bold]harshal docker[/bold]")
        else:
            console.print("\n[yellow]Installed but not in PATH. Restart your terminal and try again.[/yellow]")
    else:
        console.print("\n[yellow]Auto-install failed. Install manually:[/yellow]")
        cmds = _get_install_commands()
        for label, cmd in cmds.items():
            console.print(f"  [cyan]{label}:[/cyan] [green]{cmd}[/green]")


@app.command("status")
def status_cmd():
    """Check LazyDocker and Docker installation status."""
    console.print("[bold]LazyDocker Status[/bold]\n")

    docker_path = _find_docker()
    if docker_path:
        console.print(f"[green]Docker:[/green] {docker_path}")
        try:
            res = subprocess.run([docker_path, "--version"], capture_output=True, text=True, timeout=5)
            if res.stdout:
                console.print(f"[green]Version:[/green] {res.stdout.strip()}")
        except Exception:
            pass
    else:
        console.print("[red]Docker:[/red] NOT FOUND")

    ld_path = _find_lazydocker()
    if ld_path:
        console.print(f"[green]LazyDocker:[/green] {ld_path}")
        try:
            res = subprocess.run([ld_path, "--version"], capture_output=True, text=True, timeout=5)
            if res.stdout:
                console.print(f"[green]Version:[/green] {res.stdout.strip()}")
        except Exception:
            pass
    else:
        console.print("[red]LazyDocker:[/red] NOT FOUND (run: harshal docker install)")
