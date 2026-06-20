import os
import sys
import platform
import subprocess
import sysconfig
from pathlib import Path
from harshal.core.console import console

def get_installed_executable_path() -> Path | None:
    """
    Finds the directory and full path of the installed harshal script/executable.
    """
    executable_name = "harshal.exe" if os.name == 'nt' else "harshal"
    
    # 1. Try to find it in the current python environment
    candidates = []
    
    # If in a virtualenv or venv, scripts are in sys.prefix/Scripts (Win) or sys.prefix/bin (Unix)
    if sys.prefix != sys.base_prefix:
        if os.name == 'nt':
            candidates.append(Path(sys.prefix) / "Scripts")
        else:
            candidates.append(Path(sys.prefix) / "bin")
            
    # Standard python scripts folder
    candidates.append(Path(sysconfig.get_path('scripts')))
    
    # User-level scripts folder
    try:
        candidates.append(Path(sysconfig.get_path('scripts', f"{os.name}_user")))
    except Exception:
        pass
        
    # Additional common search directories based on user site packages
    try:
        import site
        if hasattr(site, 'getuserbase'):
            user_base = Path(site.getuserbase())
            if os.name == 'nt':
                candidates.append(user_base / "Scripts")
                py_ver = f"Python{sys.version_info.major}{sys.version_info.minor}"
                candidates.append(Path(os.environ.get('APPDATA', '')) / 'Python' / py_ver / 'Scripts')
            else:
                candidates.append(user_base / "bin")
    except Exception:
        pass

    # Search candidates and return if the executable is found
    seen = set()
    for directory in candidates:
        if not directory:
            continue
        try:
            directory = directory.resolve()
        except Exception:
            continue
        if directory in seen:
            continue
        seen.add(directory)
        
        exec_path = directory / executable_name
        if exec_path.is_file():
            return exec_path
            
    # Try looking in PATH itself in case it is already there
    shutil_path = shutil_which(executable_name)
    if shutil_path:
        return Path(shutil_path)
        
    return None

def shutil_which(cmd):
    import shutil
    res = shutil.which(cmd)
    return Path(res) if res else None

def bootstrap_windows(exec_path: Path):
    """
    Windows-specific bootstrapping:
    1. Adds directory to user PATH environment variable in the registry.
    2. Broadcasts WM_SETTINGCHANGE so running processes receive the update.
    3. Creates App Paths registry entry for Win+R and direct calling.
    4. Registers helper function in PowerShell profiles.
    """
    import winreg
    import ctypes
    from ctypes.wintypes import HWND, LPARAM, WPARAM

    scripts_dir = exec_path.parent
    console.print(f"[info]Detected Windows scripts directory: [cyan]{scripts_dir}[/cyan][/info]")
    
    # 1. Update HKCU Environment Path
    try:
        env_key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_ALL_ACCESS)
        try:
            current_path, path_type = winreg.QueryValueEx(env_key, "Path")
        except FileNotFoundError:
            current_path, path_type = "", winreg.REG_EXPAND_SZ
            
        path_list = [p.strip() for p in current_path.split(";") if p.strip()]
        scripts_dir_str = str(scripts_dir)
        
        if scripts_dir_str not in path_list:
            path_list.append(scripts_dir_str)
            new_path = ";".join(path_list)
            winreg.SetValueEx(env_key, "Path", 0, winreg.REG_EXPAND_SZ, new_path)
            console.print("[success][OK] Added scripts directory to user PATH Registry.[/success]")
            
            # Broadcast the settings change so new CMDs and PowerShells pick it up immediately
            HWND_BROADCAST = 0xFFFF
            WM_SETTINGCHANGE = 0x001A
            SMTO_ABORTIFHUNG = 0x0002
            
            try:
                ctypes.windll.user32.SendMessageTimeoutW(
                    HWND_BROADCAST,
                    WM_SETTINGCHANGE,
                    0,
                    "Environment",
                    SMTO_ABORTIFHUNG,
                    5000,
                    ctypes.byref(ctypes.c_size_t())
                )
                console.print("[success][OK] Broadcasted environment update to the system.[/success]")
            except Exception as e:
                console.print(f"[warning]! Environment update broadcasted with minor warning: {e}[/warning]")
        else:
            console.print("[info]Scripts directory already exists in user PATH Registry.[/info]")
            
        winreg.CloseKey(env_key)
    except Exception as e:
        console.print(f"[danger]Failed to update user PATH Registry: {e}[/danger]")

    # 2. Update App Paths so Win+R / cmd / powershell can launch it instantly
    app_paths = [
        r"Software\Microsoft\Windows\CurrentVersion\App Paths\harshal.exe",
        r"Software\Microsoft\Windows\CurrentVersion\App Paths\harshal"
    ]
    for app_path in app_paths:
        try:
            key = winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, app_path, 0, winreg.KEY_ALL_ACCESS)
            winreg.SetValueEx(key, "", 0, winreg.REG_SZ, str(exec_path))
            winreg.SetValueEx(key, "Path", 0, winreg.REG_SZ, str(scripts_dir))
            winreg.CloseKey(key)
        except Exception as e:
            console.print(f"[warning]! Failed to write Registry App Paths ({app_path}): {e}[/warning]")
    console.print("[success][OK] Registered Windows App Paths for `harshal`.[/success]")

    # 3. Add to PowerShell Profile
    ps_profiles = []
    # Differentiate Windows PowerShell and PowerShell Core
    for ps_cmd in ["powershell", "pwsh"]:
        try:
            res = subprocess.run(
                [ps_cmd, "-NoProfile", "-Command", "$PROFILE.CurrentUserCurrentHost"],
                capture_output=True, text=True, timeout=3
            )
            if res.returncode == 0 and res.stdout.strip():
                ps_profiles.append(Path(res.stdout.strip()))
        except Exception:
            pass
            
    for profile_path in ps_profiles:
        try:
            profile_path.parent.mkdir(parents=True, exist_ok=True)
            content = ""
            if profile_path.exists():
                content = profile_path.read_text(encoding="utf-8", errors="ignore")
                
            setup_block = (
                f"\n# Region Harshal Setup\n"
                f"if (!(Get-Command harshal -ErrorAction SilentlyContinue)) {{\n"
                f"    function harshal {{ & \"{exec_path}\" $args }}\n"
                f"}}\n"
                f"# EndRegion Harshal Setup\n"
            )
            
            if "# Region Harshal Setup" not in content:
                with open(profile_path, "a", encoding="utf-8") as f:
                    f.write(setup_block)
                console.print(f"[success][OK] Configured PowerShell profile function in [bold]{profile_path.name}[/bold].[/success]")
        except Exception as e:
            console.print(f"[warning]! Failed to configure PowerShell profile ({profile_path}): {e}[/warning]")


def bootstrap_unix(exec_path: Path):
    """
    macOS and Linux specific bootstrapping:
    1. Modifies Bash/Zsh startup profiles.
    2. Modifies Fish configuration (via fish_add_path or profile).
    3. Creates Gnome/KDE Desktop application shortcut if on Linux.
    4. Creates macOS `.command` launcher on Desktop if on macOS.
    """
    scripts_dir = exec_path.parent
    console.print(f"[info]Detected Unix scripts directory: [cyan]{scripts_dir}[/cyan][/info]")
    
    # 1. Update Bash/Zsh Profiles
    home = Path.home()
    profiles = [home / ".bashrc", home / ".zshrc", home / ".bash_profile", home / ".profile"]
    
    path_export_block = (
        f"\n# Harshal CLI Path Setup\n"
        f"export PATH=\"$PATH:{scripts_dir}\"\n"
    )
    
    modified_any = False
    for profile in profiles:
        if profile.exists() or profile.name in [".bashrc", ".zshrc"]:
            try:
                content = ""
                if profile.exists():
                    content = profile.read_text(encoding="utf-8", errors="ignore")
                
                if "# Harshal CLI Path Setup" not in content:
                    with open(profile, "a", encoding="utf-8") as f:
                        f.write(path_export_block)
                    console.print(f"[success][OK] Appended path configuration to [bold]{profile.name}[/bold].[/success]")
                    modified_any = True
            except Exception as e:
                console.print(f"[warning]! Failed to write to {profile.name}: {e}[/warning]")
                
    # 2. Fish shell integration
    try:
        # Check if fish is installed
        if shutil_which("fish"):
            # Try running native fish_add_path
            res = subprocess.run(
                ["fish", "-c", f"fish_add_path {scripts_dir}"],
                capture_output=True, text=True
            )
            if res.returncode == 0:
                console.print("[success][OK] Added path to Fish shell configuration using `fish_add_path`.[/success]")
            else:
                # Fallback to config.fish
                fish_config = home / ".config" / "fish" / "config.fish"
                fish_config.parent.mkdir(parents=True, exist_ok=True)
                fish_block = (
                    f"\n# Harshal CLI Path Setup\n"
                    f"if not contains \"{scripts_dir}\" $fish_user_paths\n"
                    f"    set -U fish_user_paths \"{scripts_dir}\" $fish_user_paths\n"
                    f"end\n"
                )
                content = ""
                if fish_config.exists():
                    content = fish_config.read_text(encoding="utf-8", errors="ignore")
                if "# Harshal CLI Path Setup" not in content:
                    with open(fish_config, "a", encoding="utf-8") as f:
                        f.write(fish_block)
                    console.print("[success][OK] Configured fish path in config.fish.[/success]")
    except Exception as e:
        console.print(f"[warning]! Failed to configure Fish shell: {e}[/warning]")

    # 3. Desktop Application Integration (Linux GNOME/Debian Console launcher)
    if platform.system() == "Linux":
        desktop_dir = home / ".local" / "share" / "applications"
        if desktop_dir.exists():
            desktop_file = desktop_dir / "harshal.desktop"
            desktop_content = (
                f"[Desktop Entry]\n"
                f"Name=Harshal Dashboard\n"
                f"Comment=Joyful AI-powered Terminal Productivity Companion\n"
                f"Exec={exec_path} dashboard\n"
                f"Icon=utilities-terminal\n"
                f"Terminal=true\n"
                f"Type=Application\n"
                f"Categories=Utility;Development;\n"
            )
            try:
                desktop_file.write_text(desktop_content, encoding="utf-8")
                # Make it executable just in case
                os.chmod(desktop_file, 0o755)
                console.print("[success][OK] Registered `harshal.desktop` (Gnome/Ubuntu Dashboard Launcher).[/success]")
            except Exception as e:
                console.print(f"[warning]! Failed to write desktop entry: {e}[/warning]")

    # 4. Desktop Shortcut Command (macOS Dashboard shortcut)
    if platform.system() == "Darwin":
        macos_desktop = home / "Desktop"
        if macos_desktop.exists():
            command_file = macos_desktop / "Harshal Dashboard.command"
            command_content = (
                f"#!/bin/bash\n"
                f"exec {exec_path} dashboard\n"
            )
            try:
                command_file.write_text(command_content, encoding="utf-8")
                os.chmod(command_file, 0o755)
                console.print("[success][OK] Created clickable 'Harshal Dashboard.command' on Desktop.[/success]")
            except Exception as e:
                console.print(f"[warning]! Failed to create macOS desktop command: {e}[/warning]")


def bootstrap_paths() -> bool:
    """
    Finds the harshal executable and bootstraps the paths automatically based on the platform.
    """
    console.print("[info]Locating installed Harshal CLI executable...[/info]")
    exec_path = get_installed_executable_path()
    
    if not exec_path:
        console.print(
            "[danger]Could not find the installed `harshal` executable.[/danger]\n"
            "[warning]Please ensure you install the package first (e.g., using `pip install .` or `pip install -e .`).[/warning]"
        )
        return False
        
    console.print(f"[success][OK] Found Harshal executable at: [bold cyan]{exec_path}[/bold cyan][/success]")
    
    if os.name == 'nt':
        bootstrap_windows(exec_path)
    else:
        bootstrap_unix(exec_path)
        
    console.print("\n[success]*** Harshal CLI path bootstrapping complete! ***[/success]")
    console.print("[info]Note: You may need to restart your terminal or run a new shell for the changes to take effect.[/info]")
    return True
