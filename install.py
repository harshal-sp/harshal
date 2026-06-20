#!/usr/bin/env python3
"""
Harshal CLI Unified Installer
Cross-platform auto-installer for all Harshal dependencies:
  - Python package (pip)
  - Glow (markdown renderer)
  - Neovim + LazyVim (IDE)
  - Agent binary (Bun)
  - PATH bootstrapping
"""

import os
import sys
import platform
import subprocess
import shutil
import stat
import urllib.request
from pathlib import Path


def _safe_rmtree(path):
    """Remove directory tree with Windows-friendly error handling."""
    def _on_rm_error(func, fpath, exc_info):
        try:
            os.chmod(fpath, stat.S_IWRITE)
            func(fpath)
        except Exception:
            pass
    try:
        shutil.rmtree(path, onerror=_on_rm_error)
    except Exception as e:
        print(f"  WARNING: Some files could not be removed: {e}")

BANNER = r"""
====================================================
     Harshal CLI - Unified Installer v2.0
   Glow Notes + LazyVim IDE Integration
====================================================
"""

# ---------------------------------------------------------------------------
# OS Detection
# ---------------------------------------------------------------------------

def detect_os() -> str:
    if sys.platform == "win32":
        return "windows"
    elif sys.platform == "darwin":
        return "macos"
    return "linux"


def detect_arch() -> str:
    machine = platform.machine().lower()
    if machine in ("x86_64", "amd64"):
        return "x86_64"
    elif machine in ("aarch64", "arm64"):
        return "arm64"
    return machine


def run(cmd, capture=False, check=False, **kwargs):
    """Run a command with optional capture."""
    print(f"  -> {' '.join(str(c) for c in cmd)}")
    if capture:
        return subprocess.run(cmd, capture_output=True, text=True, check=check, **kwargs)
    return subprocess.run(cmd, check=check, **kwargs)


# ---------------------------------------------------------------------------
# Dependency Checks
# ---------------------------------------------------------------------------

def check_python():
    print("\n[1/6] Checking Python...")
    major, minor = sys.version_info[:2]
    if major < 3 or (major == 3 and minor < 10):
        print(f"  ERROR: Python 3.10+ required (found {major}.{minor})")
        return False
    print(f"  OK: Python {major}.{minor}")
    return True


def check_install_glow():
    print("\n[2/6] Checking Glow (markdown renderer)...")
    if shutil.which("glow"):
        print("  OK: Glow already installed")
        return True

    os_name = detect_os()
    print(f"  Installing Glow for {os_name}...")

    try:
        if os_name == "windows":
            return _install_glow_windows()
        elif os_name == "macos":
            return _install_glow_macos()
        else:
            return _install_glow_linux()
    except Exception as e:
        print(f"  WARNING: Could not install Glow automatically: {e}")
        print("  Install manually: https://github.com/charmbracelet/glow")
        return False


def _install_glow_windows() -> bool:
    for cmd in [
        ["winget", "install", "charmbracelet.glow", "--accept-package-agreements", "--accept-source-agreements"],
        ["choco", "install", "glow", "-y"],
        ["scoop", "install", "glow"],
    ]:
        tool = cmd[0]
        if shutil.which(tool):
            print(f"  Using {tool}...")
            res = run(cmd, capture=True)
            if res.returncode == 0:
                print(f"  OK: Glow installed via {tool}")
                return True
    print("  WARNING: Could not install Glow. Install manually.")
    return False


def _install_glow_macos() -> bool:
    if shutil.which("brew"):
        res = run(["brew", "install", "glow"], capture=True)
        if res.returncode == 0:
            print("  OK: Glow installed via Homebrew")
            return True
    return _download_glow_binary("darwin")


def _install_glow_linux() -> bool:
    # Try package managers
    for cmds in [
        ["sudo", "apt-get", "install", "-y", "glow"],
        ["sudo", "dnf", "install", "-y", "glow"],
        ["sudo", "pacman", "-S", "--noconfirm", "glow"],
    ]:
        tool = cmds[1] if len(cmds) > 1 else cmds[0]
        if shutil.which(tool) or (tool == "apt-get" and shutil.which("apt-get")):
            res = run(cmds, capture=True)
            if res.returncode == 0:
                print(f"  OK: Glow installed via {tool}")
                return True

    # Try go install
    if shutil.which("go"):
        res = run(["go", "install", "github.com/charmbracelet/glow/v2@latest"], capture=True)
        if res.returncode == 0:
            print("  OK: Glow installed via go install")
            return True

    return _download_glow_binary("linux")


def _download_glow_binary(os_name: str) -> bool:
    arch = detect_arch()
    if os_name == "darwin":
        if arch == "arm64":
            url = "https://github.com/charmbracelet/glow/releases/latest/download/glow_Darwin_arm64.tar.gz"
        else:
            url = "https://github.com/charmbracelet/glow/releases/latest/download/glow_Darwin_x86_64.tar.gz"
    elif os_name == "linux":
        if arch == "arm64":
            url = "https://github.com/charmbracelet/glow/releases/latest/download/glow_Linux_arm64.tar.gz"
        else:
            url = "https://github.com/charmbracelet/glow/releases/latest/download/glow_Linux_x86_64.tar.gz"
    else:
        return False

    try:
        print(f"  Downloading Glow from releases...")
        install_dir = Path.home() / ".local" / "bin"
        install_dir.mkdir(parents=True, exist_ok=True)

        tmp_dir = Path(os.environ.get("TEMP", "/tmp")) / "harshal_glow_install"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        archive = tmp_dir / "glow.tar.gz"

        urllib.request.urlretrieve(url, archive)

        import tarfile
        with tarfile.open(archive) as tf:
            tf.extractall(tmp_dir)

        glow_bin = tmp_dir / "glow"
        if glow_bin.exists():
            dest = install_dir / "glow"
            shutil.copy2(glow_bin, dest)
            os.chmod(dest, 0o755)
            print(f"  OK: Glow installed to {dest}")
            return True
    except Exception as e:
        print(f"  WARNING: Binary download failed: {e}")
    return False


def check_install_neovim():
    print("\n[3/6] Checking Neovim...")
    if shutil.which("nvim"):
        print("  OK: Neovim already installed")
        return True

    os_name = detect_os()
    print(f"  Installing Neovim for {os_name}...")

    try:
        if os_name == "windows":
            return _install_nvim_windows()
        elif os_name == "macos":
            return _install_nvim_macos()
        else:
            return _install_nvim_linux()
    except Exception as e:
        print(f"  WARNING: Could not install Neovim: {e}")
        print("  Install manually: https://neovim.io/download/")
        return False


def _install_nvim_windows() -> bool:
    for cmd in [
        ["winget", "install", "Neovim.Neovim", "--accept-package-agreements", "--accept-source-agreements"],
        ["choco", "install", "neovim", "-y"],
        ["scoop", "install", "neovim"],
    ]:
        tool = cmd[0]
        if shutil.which(tool):
            print(f"  Using {tool}...")
            res = run(cmd, capture=True)
            if res.returncode == 0:
                print(f"  OK: Neovim installed via {tool}")
                return True
    return False


def _install_nvim_macos() -> bool:
    if shutil.which("brew"):
        res = run(["brew", "install", "neovim"], capture=True)
        if res.returncode == 0:
            print("  OK: Neovim installed via Homebrew")
            return True
    return False


def _install_nvim_linux() -> bool:
    for cmds in [
        ["sudo", "apt-get", "install", "-y", "neovim"],
        ["sudo", "dnf", "install", "-y", "neovim"],
        ["sudo", "pacman", "-S", "--noconfirm", "neovim"],
        ["sudo", "zypper", "install", "-y", "neovim"],
    ]:
        tool = cmds[1] if len(cmds) > 1 else cmds[0]
        if shutil.which(tool) or (tool == "apt-get" and shutil.which("apt-get")):
            res = run(cmds, capture=True)
            if res.returncode == 0:
                print(f"  OK: Neovim installed via {tool}")
                return True
    return False


def setup_lazyvim():
    print("\n[4/6] Setting up LazyVim configuration...")
    os_name = detect_os()

    if os_name == "windows":
        config_dir = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "nvim"
    else:
        config_dir = Path.home() / ".config" / "nvim"

    if (config_dir / "init.lua").exists():
        print(f"  OK: LazyVim config already exists at {config_dir}")
        return True

    print(f"  Cloning LazyVim starter to {config_dir}...")
    config_dir.parent.mkdir(parents=True, exist_ok=True)

    res = run(
        ["git", "clone", "https://github.com/LazyVim/starter", str(config_dir)],
        capture=True
    )
    if res.returncode != 0:
        print(f"  WARNING: Could not clone LazyVim starter: {res.stderr}")
        return False

    # Remove .git so user can customize
    git_dir = config_dir / ".git"
    if git_dir.exists():
        _safe_rmtree(git_dir)

    # Apply Harshal customizations
    _apply_harshal_lazyvim_config(config_dir)

    print(f"  OK: LazyVim configured at {config_dir}")
    return True


def _apply_harshal_lazyvim_config(config_dir: Path):
    """Write Harshal-specific LazyVim config files."""
    lua_config = config_dir / "lua" / "config"
    lua_config.mkdir(parents=True, exist_ok=True)
    lua_plugins = config_dir / "lua" / "plugins"
    lua_plugins.mkdir(parents=True, exist_ok=True)

    # options.lua
    (lua_config / "options.lua").write_text("""vim.opt.shiftwidth = 4
vim.opt.tabstop = 4
vim.opt.expandtab = true
vim.opt.smartindent = true
vim.opt.wrap = false
vim.opt.number = true
vim.opt.relativenumber = true
vim.opt.cursorline = true
vim.opt.termguicolors = true
vim.opt.signcolumn = "yes"
vim.opt.undofile = true
vim.opt.ignorecase = true
vim.opt.smartcase = true
vim.opt.splitright = true
vim.opt.splitbelow = true
vim.opt.scrolloff = 8
vim.opt.mouse = "a"
vim.opt.clipboard = "unnamedplus"
""", encoding="utf-8")

    # keymaps.lua
    (lua_config / "keymaps.lua").write_text("""local map = vim.keymap.set
map("n", "<C-h>", "<C-w>h", { desc = "Left window" })
map("n", "<C-j>", "<C-w>j", { desc = "Lower window" })
map("n", "<C-k>", "<C-w>k", { desc = "Upper window" })
map("n", "<C-l>", "<C-w>l", { desc = "Right window" })
map("n", "<S-l>", "<cmd>bnext<CR>", { desc = "Next buffer" })
map("n", "<S-h>", "<cmd>bprevious<CR>", { desc = "Prev buffer" })
map("n", "<leader>tt", "<cmd>terminal<CR>", { desc = "Open terminal" })
map("t", "<Esc>", "<C-\\><C-n>", { desc = "Exit terminal mode" })
map("n", "<Esc>", "<cmd>nohlsearch<CR>", { desc = "Clear highlight" })
""", encoding="utf-8")

    # autocmds.lua
    (lua_config / "autocmds.lua").write_text("""local augroup = vim.api.nvim_create_augroup
local autocmd = vim.api.nvim_create_autocmd
augroup("HarshalIDE", { clear = true })
autocmd("VimResized", { group = "HarshalIDE", callback = function() vim.cmd("tabdo wincmd =") end })
autocmd("BufWritePre", { group = "HarshalIDE", pattern = "*", command = "%s/\\\\s\\+$//e" })
autocmd("TextYankPost", { group = "HarshalIDE", callback = function() vim.highlight.on_yank({ higroup = "IncSearch", timeout = 200 }) end })
""", encoding="utf-8")

    # plugins/extras.lua
    (lua_plugins / "extras.lua").write_text("""return {
  { "nvim-treesitter/nvim-treesitter", opts = function(_, opts)
    opts.ensure_installed = vim.list_extend(opts.ensure_installed or {}, {
      "python", "javascript", "typescript", "go", "rust", "lua", "bash", "json", "yaml", "markdown",
    })
  end },
  { "williamboman/mason.nvim", opts = function(_, opts)
    opts.ensure_installed = vim.list_extend(opts.ensure_installed or {}, {
      "stylua", "black", "isort", "prettier", "eslint_d", "ruff",
    })
  end },
  { "nvim-telescope/telescope.nvim", keys = {
    { "<leader>ff", "<cmd>Telescope find_files<CR>", desc = "Find Files" },
    { "<leader>fg", "<cmd>Telescope live_grep<CR>", desc = "Live Grep" },
    { "<leader>fn", "<cmd>lua require('telescope.builtin').find_files({search_dirs={'~/harshal-notes'}})<CR>", desc = "Find Notes" },
  } },
  { "folke/which-key.nvim", opts = { spec = {
    { "<leader>n", group = "notes" },
    { "<leader>t", group = "terminal" },
  } } },
  { "kdheepak/lazygit.nvim", keys = { { "<leader>gg", "<cmd>LazyGit<CR>", desc = "LazyGit" } }, dependencies = { "nvim-lua/plenary.nvim" } },
}
""", encoding="utf-8")


def install_python_package():
    print("\n[5/6] Installing Harshal Python package...")
    choice = input("  Install mode - [1] Standard (Recommended)  [2] Developer Editable: ").strip()
    if choice == "2":
        cmd = [sys.executable, "-m", "pip", "install", "-e", ".[full]"]
        mode = "Developer Editable"
    else:
        cmd = [sys.executable, "-m", "pip", "install", ".[full]"]
        mode = "Standard"

    print(f"  Mode: {mode}")
    res = run(cmd)
    if res.returncode == 0:
        print("  OK: Package installed successfully")
        return True
    print("  ERROR: pip install failed")
    return False


def build_agent_binary():
    print("\n[6/6] Building agent binary (optional)...")
    if not shutil.which("bun"):
        print("  SKIP: Bun not found. Agent binary not built.")
        print("  Install Bun from https://bun.sh to enable the agent.")
        return

    opencode_agent_dir = Path("src") / "harshal" / "opencode_agent"
    if not opencode_agent_dir.exists():
        print("  SKIP: Agent source not found.")
        return

    try:
        bunfig = opencode_agent_dir / "bunfig.toml"
        if bunfig.exists():
            os.remove(bunfig)

        print("  Installing agent dependencies...")
        run(["bun", "install", "--ignore-scripts", "--no-progress"], cwd=str(opencode_agent_dir))

        env = os.environ.copy()
        env["HARSHAL_CHANNEL"] = "latest"
        env["HARSHAL_VERSION"] = "2.0.0"

        build_dir = opencode_agent_dir / "packages" / "harshal"
        print("  Building agent binary...")
        run(["bun", "run", "build", "--single", "--skip-embed-web-ui"], cwd=str(build_dir), env=env)
        print("  OK: Agent binary built")
    except Exception as e:
        print(f"  WARNING: Agent build failed: {e}")


def bootstrap_paths():
    print("\n[Bootstrapping] Setting up PATH and shell integration...")
    try:
        from harshal.core.installer import bootstrap_paths as bp
        bp()
    except Exception as e:
        print(f"  WARNING: Bootstrap failed: {e}")
        print("  Run manually: harshal bootstrap")


def print_summary():
    print("\n" + "=" * 50)
    print("  Harshal CLI v2.0 - Installation Complete!")
    print("=" * 50)
    print()
    print("  Quick start:")
    print("    harshal              Launch TUI dashboard")
    print("    harshal notes open   Browse notes with Glow")
    print("    harshal notes add    Save a markdown note")
    print("    harshal ide          Launch LazyVim IDE")
    print("    harshal ide install  Install LazyVim config")
    print("    harshal chat         AI chat session")
    print()
    print("  Notes stored in: ~/harshal-notes/")
    print("  Config in:       ~/.config/harshal/")
    print("  LazyVim in:      ~/.config/nvim/")
    print()
    print("  Restart your terminal, then run: harshal")
    print()


def main():
    print(BANNER)
    print(f"  OS: {detect_os()} | Arch: {detect_arch()} | Python: {sys.version_info.major}.{sys.version_info.minor}")
    print()

    # Step 1: Python check
    if not check_python():
        sys.exit(1)

    # Step 2: Install Glow
    glow_ok = check_install_glow()

    # Step 3: Install Neovim
    nvim_ok = check_install_neovim()

    # Step 4: Setup LazyVim
    if nvim_ok:
        setup_lazyvim()

    # Step 5: Install Python package
    if not install_python_package():
        sys.exit(1)

    # Step 6: Build agent binary (optional, non-fatal)
    build_agent_binary()

    # Bootstrap paths
    bootstrap_paths()

    # Summary
    print_summary()

    if not glow_ok:
        print("  NOTE: Glow was not installed. Notes will use Rich markdown fallback.")
        print("  Install Glow for the full experience: https://github.com/charmbracelet/glow")
    if not nvim_ok:
        print("  NOTE: Neovim was not installed. Run 'harshal ide install' later.")
    print()


if __name__ == "__main__":
    main()
