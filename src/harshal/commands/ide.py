import os
import sys
import platform
import shutil
import subprocess
import stat
from pathlib import Path

import typer
from rich.console import Console

app = typer.Typer(help="Launch LazyVim IDE with Harshal integration")
console = Console()

LAZYVIM_STARTER_URL = "https://github.com/LazyVim/starter"
NVIM_CONFIG_DIR_NAME = ".config/nvim"


@app.callback(invoke_without_command=True)
def ide_callback(ctx: typer.Context):
    """Launch LazyVim IDE when no subcommand is given."""
    if ctx.invoked_subcommand is None:
        _do_launch_ide()


def _safe_rmtree(path: Path) -> None:
    """Remove directory tree with Windows-friendly error handling for locked files."""
    def _on_rm_error(func, fpath, exc_info):
        try:
            os.chmod(fpath, stat.S_IWRITE)
            func(fpath)
        except Exception:
            pass

    try:
        shutil.rmtree(path, onerror=_on_rm_error)
    except Exception as e:
        console.print(f"[yellow]Warning: Some files could not be removed: {e}[/yellow]")
        console.print("[dim]You may need to manually delete the directory or restart and try again.[/dim]")


def _get_nvim_config_dir() -> Path:
    """Get the Neovim configuration directory."""
    if sys.platform == "win32":
        return Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "nvim"
    return Path.home() / NVIM_CONFIG_DIR_NAME


def _find_nvim() -> str:
    """Find nvim executable in PATH."""
    nvim = shutil.which("nvim")
    if nvim:
        return nvim
    # Windows common locations
    for p in [
        Path(os.environ.get("LOCALAPPDATA", "")) / "nvim" / "bin" / "nvim.exe",
        Path("C:/Program Files/nvim/bin/nvim.exe"),
        Path("/usr/local/bin/nvim"),
        Path("/opt/homebrew/bin/nvim"),
    ]:
        if p.is_file():
            return str(p)
    return ""


def _detect_os() -> str:
    """Detect the operating system."""
    if sys.platform == "win32":
        return "windows"
    elif sys.platform == "darwin":
        return "macos"
    return "linux"


def _install_nvim() -> bool:
    """Auto-install Neovim based on OS."""
    os_name = _detect_os()
    console.print(f"[cyan]Installing Neovim for {os_name}...[/cyan]")

    try:
        if os_name == "windows":
            return _install_nvim_windows()
        elif os_name == "macos":
            return _install_nvim_macos()
        else:
            return _install_nvim_linux()
    except Exception as e:
        console.print(f"[red]Failed to install Neovim: {e}[/red]")
        return False


def _install_nvim_windows() -> bool:
    """Install Neovim on Windows."""
    # Try winget first
    if shutil.which("winget"):
        console.print("[dim]Using winget to install Neovim...[/dim]")
        res = subprocess.run(
            ["winget", "install", "Neovim.Neovim", "--accept-package-agreements", "--accept-source-agreements"],
            capture_output=True, text=True
        )
        if res.returncode == 0:
            console.print("[green]Neovim installed via winget.[/green]")
            return True

    # Try chocolatey
    if shutil.which("choco"):
        console.print("[dim]Using chocolatey to install Neovim...[/dim]")
        res = subprocess.run(["choco", "install", "neovim", "-y"], capture_output=True, text=True)
        if res.returncode == 0:
            console.print("[green]Neovim installed via chocolatey.[/green]")
            return True

    # Try scoop
    if shutil.which("scoop"):
        console.print("[dim]Using scoop to install Neovim...[/dim]")
        res = subprocess.run(["scoop", "install", "neovim"], capture_output=True, text=True)
        if res.returncode == 0:
            console.print("[green]Neovim installed via scoop.[/green]")
            return True

    # Manual download
    console.print("[dim]Downloading Neovim release binary...[/dim]")
    return _download_nvim_binary("windows")


def _install_nvim_macos() -> bool:
    """Install Neovim on macOS."""
    if shutil.which("brew"):
        console.print("[dim]Using Homebrew to install Neovim...[/dim]")
        res = subprocess.run(["brew", "install", "neovim"], capture_output=True, text=True)
        if res.returncode == 0:
            console.print("[green]Neovim installed via Homebrew.[/green]")
            return True
    return _download_nvim_binary("macos")


def _install_nvim_linux() -> bool:
    """Install Neovim on Linux."""
    # Try apt (Debian/Ubuntu)
    for pkg_cmd in [
        ["sudo", "apt", "install", "-y", "neovim"],
        ["sudo", "dnf", "install", "-y", "neovim"],
        ["sudo", "pacman", "-S", "--noconfirm", "neovim"],
        ["sudo", "zypper", "install", "-y", "neovim"],
    ]:
        cmd_name = pkg_cmd[2] if len(pkg_cmd) > 2 else pkg_cmd[-1]
        if shutil.which(cmd_name) or (cmd_name == "apt" and shutil.which("apt-get")):
            console.print(f"[dim]Using {cmd_name} to install Neovim...[/dim]")
            res = subprocess.run(pkg_cmd, capture_output=True, text=True)
            if res.returncode == 0:
                console.print(f"[green]Neovim installed via {cmd_name}.[/green]")
                return True

    return _download_nvim_binary("linux")


def _download_nvim_binary(os_name: str) -> bool:
    """Download Neovim stable release binary."""
    import urllib.request
    import zipfile
    import tarfile

    arch = platform.machine().lower()
    if arch in ("x86_64", "amd64"):
        arch = "x86_64"
    elif arch in ("aarch64", "arm64"):
        arch = "arm64"

    if os_name == "windows":
        url = f"https://github.com/neovim/neovim/releases/latest/download/nvim-win64.zip"
    elif os_name == "macos":
        if arch == "arm64":
            url = "https://github.com/neovim/neovim/releases/latest/download/nvim-macos-arm64.tar.gz"
        else:
            url = "https://github.com/neovim/neovim/releases/latest/download/nvim-macos-x86_64.tar.gz"
    else:
        url = f"https://github.com/neovim/neovim/releases/latest/download/nvim-linux-{arch}.tar.gz"

    console.print(f"[dim]Downloading from {url}...[/dim]")
    install_dir = Path.home() / ".local" / "bin"
    install_dir.mkdir(parents=True, exist_ok=True)

    try:
        tmp_dir = Path(os.environ.get("TEMP", "/tmp")) / "harshal_nvim_install"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        archive_path = tmp_dir / url.split("/")[-1]

        urllib.request.urlretrieve(url, archive_path)

        if os_name == "windows":
            with zipfile.ZipFile(archive_path) as zf:
                zf.extractall(tmp_dir)
            nvim_bin = tmp_dir / "nvim-win64" / "bin" / "nvim.exe"
            dest = install_dir / "nvim.exe"
            shutil.copy2(nvim_bin, dest)
        else:
            with tarfile.open(archive_path) as tf:
                tf.extractall(tmp_dir)
            extracted_dirs = list(tmp_dir.glob("nvim-*"))
            if extracted_dirs:
                nvim_bin = extracted_dirs[0] / "bin" / "nvim"
                dest = install_dir / "nvim"
                shutil.copy2(nvim_bin, dest)
                os.chmod(dest, 0o755)

        console.print(f"[green]Neovim installed to {dest}[/green]")
        return True
    except Exception as e:
        console.print(f"[red]Binary download failed: {e}[/red]")
        return False


def _setup_lazyvim() -> bool:
    """Clone LazyVim starter config and apply harshal customizations."""
    config_dir = _get_nvim_config_dir()

    if (config_dir / "init.lua").exists():
        console.print("[yellow]LazyVim config already exists. Skipping clone.[/yellow]")
        return True

    console.print("[cyan]Cloning LazyVim starter config...[/cyan]")

    # Clone starter
    res = subprocess.run(
        ["git", "clone", LAZYVIM_STARTER_URL, str(config_dir)],
        capture_output=True, text=True
    )
    if res.returncode != 0:
        console.print(f"[red]Failed to clone LazyVim starter: {res.stderr}[/red]")
        return False

    # Remove .git directory so user can customize freely
    git_dir = config_dir / ".git"
    if git_dir.exists():
        _safe_rmtree(git_dir)

    # Apply Harshal customizations
    _apply_harshal_config(config_dir)

    console.print("[green]LazyVim configured with Harshal extras.[/green]")
    return True


def _apply_harshal_config(config_dir: Path) -> None:
    """Apply Harshal-specific LazyVim configuration."""
    # Ensure lua/config directory exists
    lua_config = config_dir / "lua" / "config"
    lua_config.mkdir(parents=True, exist_ok=True)

    lua_plugins = config_dir / "lua" / "plugins"
    lua_plugins.mkdir(parents=True, exist_ok=True)

    # Write options.lua
    options_lua = lua_config / "options.lua"
    if not options_lua.exists():
        options_lua.write_text('''vim.opt.shiftwidth = 4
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
vim.opt.sidescrolloff = 8
''', encoding="utf-8")

    # Write keymaps.lua
    keymaps_lua = lua_config / "keymaps.lua"
    if not keymaps_lua.exists():
        keymaps_lua.write_text('''local map = vim.keymap.set

-- Harshal IDE keymaps
map("n", "<leader>nh", "<cmd>lua require('harshal.notes').open()<CR>", { desc = "Open Harshal Notes" })
map("n", "<leader>nd", "<cmd>lua require('harshal.notes').daily()<CR>", { desc = "Daily Note" })
map("n", "<leader>nf", "<cmd>lua require('harshal.notes').find()<CR>", { desc = "Find Notes" })

-- Better window navigation
map("n", "<C-h>", "<C-w>h", { desc = "Move to left window" })
map("n", "<C-j>", "<C-w>j", { desc = "Move to lower window" })
map("n", "<C-k>", "<C-w>k", { desc = "Move to upper window" })
map("n", "<C-l>", "<C-w>l", { desc = "Move to right window" })

-- Buffer navigation
map("n", "<S-l>", "<cmd>bnext<CR>", { desc = "Next buffer" })
map("n", "<S-h>", "<cmd>bprevious<CR>", { desc = "Previous buffer" })

-- Terminal
map("n", "<leader>tt", "<cmd>terminal<CR>", { desc = "Open terminal" })
map("t", "<Esc>", "<C-\\><C-n>", { desc = "Exit terminal mode" })
''', encoding="utf-8")

    # Write autocmds.lua
    autocmds_lua = lua_config / "autocmds.lua"
    if not autocmds_lua.exists():
        autocmds_lua.write_text('''local augroup = vim.api.nvim_create_augroup
local autocmd = vim.api.nvim_create_autocmd

augroup("HarshalIDE", { clear = true })

-- Auto-resize splits when terminal resizes
autocmd("VimResized", {
    group = "HarshalIDE",
    callback = function() vim.cmd("tabdo wincmd =") end,
})

-- Remove trailing whitespace on save
autocmd("BufWritePre", {
    group = "HarshalIDE",
    pattern = "*",
    command = "%s/\\s\\+$//e",
})

-- Highlight on yank
autocmd("TextYankPost", {
    group = "HarshalIDE",
    callback = function() vim.highlight.on_yank({ higroup = "IncSearch", timeout = 200 }) end,
})
''', encoding="utf-8")

    # Write harshal plugin config
    harshal_plugin = lua_plugins / "harshal.lua"
    harshal_plugin.write_text('''return {
  {
    "nvim-treesitter/nvim-treesitter",
    opts = function(_, opts)
      opts.ensure_installed = vim.list_extend(opts.ensure_installed or {}, {
        "python", "javascript", "typescript", "go", "rust", "lua", "bash", "json", "yaml", "markdown",
      })
    end,
  },
  {
    "neovim/nvim-lspconfig",
    opts = {
      servers = {
        pyright = {},
        ts_ls = {},
        gopls = {},
        rust_analyzer = {},
        lua_ls = {},
        jsonls = {},
        yamlls = {},
      },
    },
  },
  {
    "williamboman/mason.nvim",
    opts = function(_, opts)
      opts.ensure_installed = vim.list_extend(opts.ensure_installed or {}, {
        "pyright", "ts_ls", "gopls", "rust-analyzer", "lua-language-server",
        "json-lsp", "yaml-language-server",
        "stylua", "black", "isort", "prettier", "eslint_d",
      })
    end,
  },
  {
    "nvim-telescope/telescope.nvim",
    keys = {
      { "<leader>ff", "<cmd>Telescope find_files<CR>", desc = "Find Files" },
      { "<leader>fg", "<cmd>Telescope live_grep<CR>", desc = "Live Grep" },
      { "<leader>fb", "<cmd>Telescope buffers<CR>", desc = "Buffers" },
      { "<leader>fh", "<cmd>Telescope help_tags<CR>", desc = "Help Tags" },
      { "<leader>fn", "<cmd>Telescope find_files search_dirs={'~/harshal-notes'}<CR>", desc = "Find Notes" },
    },
  },
  {
    "folke/which-key.nvim",
    opts = {
      spec = {
        { "<leader>n", group = "notes" },
        { "<leader>t", group = "terminal" },
      },
    },
  },
  {
    "akinsho/bufferline.nvim",
    opts = {
      options = {
        diagnostics = "nvim_lsp",
        always_show_bufferline = false,
        offsets = {
          { filetype = "neo-tree", text = "File Explorer", highlight = "Directory", separator = true },
        },
      },
    },
  },
  {
    "lualine.nvim",
    opts = function(_, opts)
      opts.sections.lualine_x = {
        {
          "diagnostics",
          symbols = { error = " ", warn = " ", info = " ", hint = " " },
        },
        "encoding",
        "fileformat",
        "filetype",
      }
    end,
  },
}
''', encoding="utf-8")

    # Write init.lua if not exists
    init_lua = config_dir / "init.lua"
    if not init_lua.exists():
        init_lua.write_text('''-- Harshal IDE - LazyVim Configuration
-- Bootstrap lazy.nvim
local lazypath = vim.fn.stdpath("data") .. "/lazy/lazy.nvim"
if not vim.loop.fs_stat(lazypath) then
  vim.fn.system({
    "git", "clone", "--filter=blob:none",
    "https://github.com/folke/lazy.nvim.git",
    "--branch=stable", lazypath,
  })
end
vim.opt.rtp:prepend(lazypath)

require("lazy").setup({
  spec = {
    { "LazyVim/LazyVim", import = "lazyvim.plugins" },
    { import = "plugins" },
  },
  defaults = { lazy = false, version = false },
  checker = { enabled = true },
  performance = {
    rtp = {
      disabled_plugins = {
        "gzip", "tar", "tohtml", "tutor", "zip",
      },
    },
  },
})
''', encoding="utf-8")


def _do_launch_ide(file=None, install=False, update=False):
    """Core logic for launching LazyVim IDE."""
    nvim_path = _find_nvim()

    if not nvim_path:
        console.print("[yellow]Neovim not found.[/yellow]")
        console.print("[cyan]Attempting auto-install...[/cyan]")
        if not _install_nvim():
            console.print("[red]Could not install Neovim. Please install manually:[/red]")
            console.print("[dim]https://neovim.io/download/[/dim]")
            return
        nvim_path = _find_nvim()
        if not nvim_path:
            console.print("[red]Neovim installed but not in PATH. Restart your terminal and try again.[/red]")
            return

    config_dir = _get_nvim_config_dir()

    if install or not (config_dir / "init.lua").exists():
        if not _setup_lazyvim():
            return

    if update:
        console.print("[cyan]Updating LazyVim plugins...[/cyan]")
        res = subprocess.run(
            [nvim_path, "--headless", "+Lazy update", "+qa"],
            capture_output=True, text=True
        )
        if res.returncode == 0:
            console.print("[green]Plugins updated.[/green]")
        else:
            console.print(f"[yellow]Update finished with warnings: {res.stderr[:200]}[/yellow]")
        return

    cmd = [nvim_path]
    if file:
        cmd.append(file)

    console.print(f"[cyan]Launching Harshal IDE (LazyVim)...[/cyan]")
    try:
        subprocess.run(cmd)
    except KeyboardInterrupt:
        pass


@app.command("launch")
def launch_ide(
    file: str = typer.Argument(None, help="File or directory to open"),
    install: bool = typer.Option(False, "--install", help="Force reinstall LazyVim config"),
    update: bool = typer.Option(False, "--update", help="Update LazyVim plugins"),
):
    """Launch Neovim with LazyVim (auto-installs if needed)."""
    _do_launch_ide(file, install, update)


@app.command("install")
def install_cmd():
    """Force install/reinstall LazyVim configuration."""
    nvim_path = _find_nvim()

    if not nvim_path:
        console.print("[cyan]Neovim not found. Installing...[/cyan]")
        if not _install_nvim():
            console.print("[red]Failed to install Neovim.[/red]")
            return

    config_dir = _get_nvim_config_dir()
    if config_dir.exists():
        confirm = typer.confirm("Existing config found. Overwrite?", default=False)
        if not confirm:
            return
        _safe_rmtree(config_dir)

    if _setup_lazyvim():
        console.print("[green]Harshal IDE installed successfully![/green]")
        console.print("[dim]Run: harshal ide[/dim]")


@app.command("update")
def update_cmd():
    """Update LazyVim plugins."""
    nvim_path = _find_nvim()
    if not nvim_path:
        console.print("[red]Neovim not found.[/red]")
        return

    console.print("[cyan]Updating LazyVim plugins...[/cyan]")
    subprocess.run([nvim_path, "--headless", "+Lazy update", "+qa"])


@app.command("config")
def config_cmd():
    """Open LazyVim config directory."""
    config_dir = _get_nvim_config_dir()
    if not config_dir.exists():
        console.print("[yellow]LazyVim config not found. Run: harshal ide install[/yellow]")
        return

    console.print(f"[cyan]LazyVim config: {config_dir}[/cyan]")

    # Try to open in nvim
    nvim_path = _find_nvim()
    if nvim_path:
        try:
            subprocess.run([nvim_path, str(config_dir)])
        except KeyboardInterrupt:
            pass
    else:
        # Fallback to system open
        import webbrowser
        webbrowser.open(str(config_dir))


@app.command("status")
def status():
    """Check LazyVim IDE status."""
    nvim_path = _find_nvim()
    config_dir = _get_nvim_config_dir()

    console.print("[bold]Harshal IDE Status[/bold]\n")

    if nvim_path:
        console.print(f"[green]Neovim:[/green] {nvim_path}")
        # Get version
        try:
            res = subprocess.run([nvim_path, "--version"], capture_output=True, text=True, timeout=5)
            version_line = res.stdout.split("\n")[0] if res.stdout else "unknown"
            console.print(f"[green]Version:[/green] {version_line}")
        except Exception:
            pass
    else:
        console.print("[red]Neovim:[/red] NOT FOUND")

    if config_dir.exists() and (config_dir / "init.lua").exists():
        console.print(f"[green]LazyVim Config:[/green] {config_dir}")
    else:
        console.print("[red]LazyVim Config:[/red] NOT FOUND (run: harshal ide install)")

    plugins_dir = config_dir / "lua" / "plugins"
    if plugins_dir.exists():
        plugins = list(plugins_dir.glob("*.lua"))
        console.print(f"[green]Plugins:[/green] {len(plugins)} config file(s)")
        for p in plugins:
            console.print(f"  [dim]- {p.name}[/dim]")


@app.command("fix")
def fix_cmd():
    """Fix known LazyVim config issues (ts_ls Mason error, etc.)."""
    config_dir = _get_nvim_config_dir()
    extras_file = config_dir / "lua" / "plugins" / "extras.lua"

    if not extras_file.exists():
        console.print("[yellow]No extras.lua found. Nothing to fix.[/yellow]")
        return

    content = extras_file.read_text(encoding="utf-8")

    if "ts_ls" in content:
        console.print("[cyan]Found problematic ts_ls in Mason config. Fixing...[/cyan]")
        _apply_harshal_lazyvim_config(config_dir)
        console.print("[green]Fixed! LazyVim config updated.[/green]")
        console.print("[dim]Restart Neovim or run :Lazy sync[/dim]")
    else:
        console.print("[green]Config looks good. No ts_ls issue found.[/green]")
