import platform
import sys
from textual.app import ComposeResult
from textual.containers import Container, Vertical
from textual.widgets import Label, ProgressBar, Static

from harshal.commands.system_cmd import get_cpu_model, get_gpu_info

class SystemScreen(Container):
    """Live hardware telemetry and system matrix diagnostic screen."""

    def compose(self) -> ComposeResult:
        with Vertical(id="system-container"):
            yield Label("📈 Live System Matrix Telemetry", id="system-title")
            
            # CPU
            yield Vertical(
                Label("🖥️ CPU Utilization", classes="gauge-label"),
                ProgressBar(id="cpu-progress", show_percentage=True, show_eta=False),
                Static("", id="cpu-stats"),
                classes="gauge-card"
            )
            
            # RAM
            yield Vertical(
                Label("🖲️ RAM / Memory Utilization", classes="gauge-label"),
                ProgressBar(id="ram-progress", show_percentage=True, show_eta=False),
                Static("", id="ram-stats"),
                classes="gauge-card"
            )
            
            # Disk
            yield Vertical(
                Label("💽 Disk Space Utilization", classes="gauge-label"),
                ProgressBar(id="disk-progress", show_percentage=True, show_eta=False),
                Static("", id="disk-stats"),
                classes="gauge-card"
            )
            
            # Specs Card
            yield Vertical(
                Label("⚙️ System Specifications", classes="gauge-label"),
                Static("", id="specs-details"),
                classes="gauge-card",
                id="specs-card"
            )

    def on_mount(self) -> None:
        self.has_psutil = True
        try:
            import psutil
        except ImportError:
            self.has_psutil = False
            
        self.load_system_specs()
        
        if self.has_psutil:
            self.update_telemetry()
            # Set interval to refresh metrics every 1.5 seconds
            self.refresh_timer = self.set_interval(1.5, self.update_telemetry)
        else:
            self.show_missing_dependency_warning()

    def show_missing_dependency_warning(self) -> None:
        """Alerts the user how to install psutil dependency."""
        self.query_one("#cpu-stats", Static).update(
            "[bold red]psutil is missing.[/bold red]\n"
            "To enable real-time hardware matrix feeds, install the psutil dependency:\n"
            "[bold green]pip install psutil[/bold green] or [bold green]pip install harshal[system][/bold green]"
        )
        self.query_one("#cpu-progress", ProgressBar).visible = False
        self.query_one("#ram-progress", ProgressBar).visible = False
        self.query_one("#disk-progress", ProgressBar).visible = False

    def load_system_specs(self) -> None:
        """Resolves system specs and displays them in a panel."""
        os_name = f"{platform.system()} {platform.release()}"
        os_kernel = platform.version()
        cpu_model = get_cpu_model()
        gpu_info = get_gpu_info()
        python_ver = sys.version.split()[0]
        
        specs_str = (
            f"💻 OS Platform:    [cyan]{os_name}[/cyan]\n"
            f"💿 Kernel Version: [cyan]{os_kernel}[/cyan]\n"
            f"🖥️ CPU Model:      [cyan]{cpu_model}[/cyan]\n"
            f"🔌 GPU & Driver:    [cyan]{gpu_info}[/cyan]\n"
            f"🐍 Python Runtime: [dim]v{python_ver}[/dim]"
        )
        self.query_one("#specs-details", Static).update(specs_str)

    def update_telemetry(self) -> None:
        """Fetches telemetry metrics using psutil and updates widgets."""
        if not self.has_psutil:
            return
            
        import psutil
        
        # 1. CPU
        cpu_percent = psutil.cpu_percent(interval=None)
        cpu_pbar = self.query_one("#cpu-progress", ProgressBar)
        cpu_pbar.total = 100
        cpu_pbar.progress = int(cpu_percent)
        
        cpu_cores = psutil.cpu_count()
        self.query_one("#cpu-stats", Static).update(f"Cores: [cyan]{cpu_cores}[/cyan] | Load: [accent]{cpu_percent:.1f}%[/accent]")
        
        # 2. RAM
        mem = psutil.virtual_memory()
        ram_percent = mem.percent
        ram_pbar = self.query_one("#ram-progress", ProgressBar)
        ram_pbar.total = 100
        ram_pbar.progress = int(ram_percent)
        
        used_gb = mem.used / (1024 ** 3)
        total_gb = mem.total / (1024 ** 3)
        self.query_one("#ram-stats", Static).update(f"RAM Used: [cyan]{used_gb:.1f} GB[/cyan] / [dim]{total_gb:.1f} GB[/dim]")
        
        # 3. Disk
        disk = psutil.disk_usage('/')
        disk_percent = disk.percent
        disk_pbar = self.query_one("#disk-progress", ProgressBar)
        disk_pbar.total = 100
        disk_pbar.progress = int(disk_percent)
        
        disk_used = disk.used / (1024 ** 3)
        disk_total = disk.total / (1024 ** 3)
        self.query_one("#disk-stats", Static).update(f"Disk Space Used: [cyan]{disk_used:.1f} GB[/cyan] / [dim]{disk_total:.1f} GB[/dim]")
