import os
import sys
import platform
import subprocess
import shutil
from pathlib import Path
from typing import Optional, Tuple, Dict, Any, List
import time

# ==========================================
# 1. Clipboard Helpers
# ==========================================
def write_clipboard(text: str) -> bool:
    """Writes text to the system clipboard, with graceful fallbacks."""
    try:
        import pyperclip
        pyperclip.copy(text)
        return True
    except Exception:
        pass

    # Platform-specific native fallbacks
    try:
        system = platform.system()
        if system == "Windows":
            # Call PowerShell Set-Clipboard
            process = subprocess.Popen(
                ["powershell", "-NoProfile", "-Command", "Set-Clipboard -Value $Input"],
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            process.communicate(input=text)
            return process.returncode == 0
        elif system == "Darwin":
            # macOS pbcopy
            process = subprocess.Popen(["pbcopy"], stdin=subprocess.PIPE)
            process.communicate(input=text.encode("utf-8"))
            return process.returncode == 0
        else:
            # Linux xclip / xsel
            for cmd in [["xclip", "-selection", "clipboard"], ["xsel", "--clipboard", "--input"]]:
                try:
                    process = subprocess.Popen(cmd, stdin=subprocess.PIPE)
                    process.communicate(input=text.encode("utf-8"))
                    if process.returncode == 0:
                        return True
                except FileNotFoundError:
                    continue
    except Exception:
        pass
    return False

def read_clipboard() -> str:
    """Reads text from the system clipboard, with graceful fallbacks."""
    try:
        import pyperclip
        return pyperclip.paste()
    except Exception:
        pass

    # Platform-specific native fallbacks
    try:
        system = platform.system()
        if system == "Windows":
            # Call PowerShell Get-Clipboard
            res = subprocess.run(
                ["powershell", "-NoProfile", "-Command", "Get-Clipboard"],
                capture_output=True,
                text=True,
                check=True
            )
            return res.stdout.strip()
        elif system == "Darwin":
            # macOS pbpaste
            res = subprocess.run(["pbpaste"], capture_output=True, text=True, check=True)
            return res.stdout
        else:
            # Linux xclip / xsel
            for cmd in [["xclip", "-selection", "clipboard", "-o"], ["xsel", "--clipboard", "--output"]]:
                try:
                    res = subprocess.run(cmd, capture_output=True, text=True)
                    if res.returncode == 0:
                        return res.stdout
                except FileNotFoundError:
                    continue
    except Exception:
        pass
    return ""

# ==========================================
# 2. System Dashboard Info Helpers
# ==========================================
def get_system_info() -> Dict[str, Any]:
    """Retrieves current CPU, RAM, Disk, and OS details."""
    info = {
        "os": f"{platform.system()} {platform.release()}",
        "os_details": f"{platform.platform()} ({platform.machine()})",
        "cpu_count": os.cpu_count() or 0,
        "cpu_usage": 0.0,
        "ram_total": 0,
        "ram_used": 0,
        "ram_free": 0,
        "ram_percent": 0.0,
        "disk_total": 0,
        "disk_used": 0,
        "disk_free": 0,
        "disk_percent": 0.0
    }

    # Retrieve Disk Usage (Built-in standard library, highly reliable)
    try:
        path = "C:\\" if platform.system() == "Windows" else "/"
        total, used, free = shutil.disk_usage(path)
        info["disk_total"] = total
        info["disk_used"] = used
        info["disk_free"] = free
        info["disk_percent"] = round((used / total) * 100, 1) if total else 0.0
    except Exception:
        pass

    # Try psutil first for CPU & Memory
    try:
        import psutil
        info["cpu_usage"] = psutil.cpu_percent(interval=0.1)
        mem = psutil.virtual_memory()
        info["ram_total"] = mem.total
        info["ram_used"] = mem.used
        info["ram_free"] = mem.available
        info["ram_percent"] = mem.percent
        return info
    except ImportError:
        pass

    # Native fallbacks for Memory & CPU
    try:
        system = platform.system()
        if system == "Windows":
            # RAM using wmic
            res = subprocess.run(
                ["wmic", "OS", "get", "FreePhysicalMemory,TotalVisibleMemorySize", "/Value"],
                capture_output=True, text=True, check=True
            )
            data = {}
            for line in res.stdout.splitlines():
                if "=" in line:
                    k, v = line.split("=", 1)
                    data[k.strip()] = int(v.strip())
            if "TotalVisibleMemorySize" in data and "FreePhysicalMemory" in data:
                total_kb = data["TotalVisibleMemorySize"]
                free_kb = data["FreePhysicalMemory"]
                info["ram_total"] = total_kb * 1024
                info["ram_free"] = free_kb * 1024
                info["ram_used"] = (total_kb - free_kb) * 1024
                info["ram_percent"] = round(((total_kb - free_kb) / total_kb) * 100, 1)

            # CPU using wmic
            res_cpu = subprocess.run(
                ["wmic", "cpu", "get", "loadpercentage", "/Value"],
                capture_output=True, text=True
            )
            for line in res_cpu.stdout.splitlines():
                if "LoadPercentage" in line and "=" in line:
                    info["cpu_usage"] = float(line.split("=", 1)[1].strip())

        elif system == "Linux":
            # RAM from /proc/meminfo
            with open("/proc/meminfo", "r") as f:
                lines = f.readlines()
            mem_info = {}
            for line in lines:
                parts = line.split(":")
                if len(parts) == 2:
                    k = parts[0].strip()
                    v = parts[1].replace("kB", "").strip()
                    mem_info[k] = int(v) * 1024
            if "MemTotal" in mem_info and "MemAvailable" in mem_info:
                info["ram_total"] = mem_info["MemTotal"]
                info["ram_free"] = mem_info["MemAvailable"]
                info["ram_used"] = mem_info["MemTotal"] - mem_info["MemAvailable"]
                info["ram_percent"] = round((info["ram_used"] / info["ram_total"]) * 100, 1)

            # CPU from /proc/loadavg
            with open("/proc/loadavg", "r") as f:
                load = f.read().split()[0]
                info["cpu_usage"] = round((float(load) / (os.cpu_count() or 1)) * 100, 1)

        elif system == "Darwin":
            # RAM using sysctl
            res = subprocess.run(["sysctl", "hw.memsize"], capture_output=True, text=True)
            if res.returncode == 0:
                info["ram_total"] = int(res.stdout.split(":")[1].strip())
            # For macOS CPU/RAM usage details, we default to basic loads
            res_load = subprocess.run(["sysctl", "vm.loadavg"], capture_output=True, text=True)
            if res_load.returncode == 0:
                load = res_load.stdout.split("{")[1].split("}")[0].split()[0]
                info["cpu_usage"] = round((float(load) / (os.cpu_count() or 1)) * 100, 1)
    except Exception:
        pass

    return info

# ==========================================
# 3. Desktop Notification Helpers
# ==========================================
def trigger_notification(title: str, message: str) -> None:
    """Triggers a desktop alert notification."""
    try:
        import plyer
        plyer.notification.notify(
            title=title,
            message=message,
            app_name="Harshal CLI",
            timeout=5
        )
        return
    except Exception:
        pass

    # Native fallbacks
    try:
        system = platform.system()
        if system == "Windows":
            # PowerShell balloon notification
            ps_script = (
                f"[void][System.Reflection.Assembly]::LoadWithPartialName('System.Windows.Forms'); "
                f"$toast = New-Object System.Windows.Forms.NotifyIcon; "
                f"$toast.Icon = [System.Drawing.SystemIcons]::Information; "
                f"$toast.BalloonTipTitle = '{title}'; "
                f"$toast.BalloonTipText = '{message}'; "
                f"$toast.Visible = $true; "
                f"$toast.ShowBalloonTip(5000);"
            )
            subprocess.run(["powershell", "-NoProfile", "-Command", ps_script], capture_output=True)
        elif system == "Darwin":
            # AppleScript notification
            os_script = f'display notification "{message}" with title "{title}"'
            subprocess.run(["osascript", "-e", os_script])
        else:
            # Linux notify-send
            subprocess.run(["notify-send", title, message])
    except Exception:
        pass

# ==========================================
# 4. Sound Effect Helpers
# ==========================================
def play_sound(sound_type: str = "info") -> None:
    """Plays a notification or feedback chime sound."""
    try:
        import chime
        if sound_type == "success":
            chime.success()
        elif sound_type == "warning":
            chime.warning()
        elif sound_type == "error":
            chime.error()
        else:
            chime.info()
        return
    except Exception:
        pass

    # Native fallbacks
    try:
        system = platform.system()
        if system == "Windows":
            import winsound
            if sound_type == "error":
                winsound.MessageBeep(winsound.MB_ICONHAND)
            elif sound_type == "warning":
                winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
            else:
                winsound.MessageBeep(winsound.MB_OK)
        elif system == "Darwin":
            # Use macOS built-in system sound
            snd_file = "/System/Library/Sounds/Glass.aiff"
            if sound_type in ["error", "warning"]:
                snd_file = "/System/Library/Sounds/Basso.aiff"
            subprocess.run(["afplay", snd_file], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            # Linux ASCII bell (PC speaker / terminal alert)
            sys.stdout.write("\a")
            sys.stdout.flush()
    except Exception:
        # Fallback to terminal bell
        try:
            sys.stdout.write("\a")
            sys.stdout.flush()
        except Exception:
            pass

# ==========================================
# 5. Shell History Reader Helpers
# ==========================================
def _get_history_file_path(shell: str) -> Optional[Path]:
    """Locates the shell history file based on shell type and platform."""
    home = Path.home()
    if shell == "powershell":
        if platform.system() == "Windows":
            return Path(os.environ.get("APPDATA", "")) / "Microsoft" / "Windows" / "PowerShell" / "PSReadLine" / "ConsoleHost_history.txt"
        else:
            return home / ".local" / "share" / "powershell" / "PSReadLine" / "ConsoleHost_history.txt"
    elif shell == "zsh":
        histfile = os.environ.get("HISTFILE")
        if histfile:
            return Path(histfile)
        return home / ".zsh_history"
    elif shell == "bash":
        histfile = os.environ.get("HISTFILE")
        if histfile:
            return Path(histfile)
        return home / ".bash_history"
    elif shell == "fish":
        return home / ".local" / "share" / "fish" / "fish_history"
    return None

def detect_shell_type() -> str:
    """Detects active shell based on environment variables or process."""
    shell_env = os.environ.get("SHELL", "").lower()
    if "zsh" in shell_env:
        return "zsh"
    elif "bash" in shell_env:
        return "bash"
    elif "fish" in shell_env:
        return "fish"
        
    # Check parent process details on Windows or fallback
    if platform.system() == "Windows":
        # Check PSModulePath to differentiate CMD vs PowerShell
        if os.environ.get("PSModulePath"):
            return "powershell"
        return "cmd"
        
    return "bash"

def read_shell_history(shell_type: str, max_age_seconds: int = 3600) -> List[Tuple[str, Optional[int], float]]:
    """
    Reads the history of the specified shell type.
    Returns list of tuples: (command, exit_code, timestamp).
    Since most shell history formats do not contain exit codes, exit_code defaults to None.
    """
    history_path = _get_history_file_path(shell_type)
    if not history_path or not history_path.exists():
        return []

    commands = []
    now = time.time()

    try:
        if shell_type in ["bash", "powershell"]:
            # Simple text files, one command per line (roughly)
            with open(history_path, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()
            
            # Since standard bash/powershell histories do not contain timestamps on average,
            # we check the file modification time and return the last few commands
            # assuming they are recent.
            mtime = history_path.stat().st_mtime
            # Only read if the file was modified within the time limit
            if now - mtime <= max_age_seconds:
                for line in lines[-50:]:  # Last 50 commands
                    cmd = line.strip()
                    if cmd:
                        commands.append((cmd, None, mtime))
                        
        elif shell_type == "zsh":
            # Zsh history looks like: : 1623456789:0;command
            with open(history_path, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()
            
            for line in lines[-100:]:
                line = line.strip()
                if line.startswith(":"):
                    try:
                        # Extract timestamp and command
                        parts = line.split(";", 1)
                        if len(parts) == 2:
                            meta, cmd = parts
                            ts_part = meta.split(":")[1].strip()
                            ts = float(ts_part)
                            if now - ts <= max_age_seconds:
                                commands.append((cmd.strip(), None, ts))
                    except Exception:
                        # Fallback for plain lines
                        commands.append((line, None, now))
                elif line:
                    commands.append((line, None, now))
                    
        elif shell_type == "fish":
            # Fish is YAML-like:
            # - cmd: git status
            #   when: 1687201738
            with open(history_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
                
            entries = content.split("- cmd:")
            for entry in entries[-50:]:
                if not entry.strip():
                    continue
                cmd_line = ""
                ts = now
                for line in entry.splitlines():
                    if not cmd_line and line.strip():
                        cmd_line = line.strip()
                    if "when:" in line:
                        try:
                            ts = float(line.split("when:")[1].strip())
                        except Exception:
                            pass
                if cmd_line and (now - ts <= max_age_seconds):
                    commands.append((cmd_line, None, ts))
    except Exception:
        pass

    return commands

def get_last_command() -> Tuple[Optional[str], Optional[int]]:
    """
    Retrieves the last run shell command, ignoring 'harshal' or Python 
    runner wrapper calls to avoid self-referencing.
    """
    shell_type = detect_shell_type()
    if shell_type == "cmd":
        # CMD does not maintain an on-disk session history file we can query
        return None, None

    # Read last 1 hour of commands
    history = read_shell_history(shell_type, max_age_seconds=3600)
    if not history:
        return None, None

    # Filter out any command containing 'harshal' or python commands executing harshal
    filtered = []
    for cmd, exit_code, ts in reversed(history):
        cmd_lower = cmd.lower()
        if "harshal" in cmd_lower:
            continue
        if "python" in cmd_lower and ("-m" in cmd_lower or "setup.py" in cmd_lower):
            continue
        filtered.append((cmd, exit_code))

    if filtered:
        return filtered[0] # Return the most recent matching command
    return None, None
