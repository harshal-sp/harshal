import sys
import os
import urllib.request
import urllib.parse
import typer
from rich.panel import Panel
from harshal.core.console import console
from harshal.core.database import add_xp
from harshal.core.config import get_config_value

app = typer.Typer(help="Content sharing and QR code utilities")

def get_input_content(path: str = None) -> str:
    """Read content from stdin or a file path."""
    if not sys.stdin.isatty():
        return sys.stdin.read()
    elif path:
        if not os.path.exists(path):
            console.print(f"[danger]Error: File not found at '{path}'[/danger]")
            raise typer.Exit(1)
        try:
            with open(path, "r", encoding="utf-8", errors="replace") as f:
                return f.read()
        except Exception as e:
            console.print(f"[danger]Error reading file: {e}[/danger]")
            raise typer.Exit(1)
    return ""

@app.command()
def paste(
    path: str = typer.Argument(None, help="Path to file to paste (optional if piped)"),
    title: str = typer.Option(None, "--title", "-t", help="Title for the paste"),
    expiry: str = typer.Option(None, "--expiry", "-e", help="Expiry: oneday, oneweek, or onemonth"),
):
    """Upload content to pastebin (dpaste.org) and get a shareable URL."""
    content = get_input_content(path)
    
    if not content.strip():
        console.print("[warning]No content provided to paste. Pipe some input or specify a file path.[/warning]")
        raise typer.Exit(1)
        
    # Get config default if not overridden
    expiry_val = expiry or get_config_value("dpaste_expiry") or "oneweek"
    
    # Send request to dpaste.org
    # API specs: POST to https://dpaste.org/api/ with:
    # content = text
    # expiry_days = days (optional) or expiry = 'oneweek' etc
    url = "https://dpaste.org/api/"
    
    data = {
        "content": content,
        "expiry": expiry_val
    }
    if title:
        data["title"] = title
        
    encoded_data = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(url, data=encoded_data, method="POST")
    
    try:
        with console.status("[accent]Uploading content to dpaste...[/accent]"):
            with urllib.request.urlopen(req, timeout=10) as response:
                paste_url = response.read().decode("utf-8").strip()
                
        # Remove surrounding quotes if any
        paste_url = paste_url.strip('"').strip("'")
        
        console.print(Panel(
            f"🚀 [bold green]Paste created successfully![/bold green]\n\nURL: [cyan underline][link={paste_url}]{paste_url}[/link][/cyan underline]\nExpires in: {expiry_val}",
            title="Pastebin Upload",
            expand=False
        ))
        
        add_xp("created_paste", 15)
    except Exception as e:
        console.print(f"[danger]Failed to upload paste: {e}[/danger]")
        raise typer.Exit(1)

@app.command()
def qr(
    data: str = typer.Argument(None, help="URL or text to convert to QR (optional if piped)")
):
    """Generate a scanable ASCII QR code in the terminal."""
    qr_data = data
    if not qr_data:
        qr_data = get_input_content()
        
    if not qr_data or not qr_data.strip():
        console.print("[warning]No data provided for QR code. Provide a string argument or pipe input.[/warning]")
        raise typer.Exit(1)
        
    qr_data = qr_data.strip()
    
    encoded_qr_data = urllib.parse.quote(qr_data)
    url = f"https://qrenco.de/{encoded_qr_data}"
    
    headers = {"User-Agent": "curl/7.64.1"}
    req = urllib.request.Request(url, headers=headers)
    
    try:
        with console.status("[accent]Generating QR code...[/accent]"):
            with urllib.request.urlopen(req, timeout=10) as response:
                qr_code_ascii = response.read().decode("utf-8")
                
        console.print(f"\n[bold]QR Code for: [cyan]{qr_data}[/cyan][/bold]\n")
        console.print(qr_code_ascii)
        console.print("")
        
        add_xp("generated_qr", 15)
    except Exception as e:
        console.print(f"[warning]Failed to generate terminal QR code: {e}[/warning]")
        google_chart_url = f"https://chart.googleapis.com/chart?cht=qr&chs=300x300&chl={urllib.parse.quote(qr_data)}"
        console.print(f"Here is a link to your QR code instead:\n[cyan underline][link={google_chart_url}]{google_chart_url}[/link][/cyan underline]")
        add_xp("generated_qr_fallback", 5)

@app.command("session")
def share_session(
    session_id: str = typer.Argument(..., help="The session ID to share (e.g. 'default')")
):
    """Export a chat session's conversation history, upload it, and show a QR code."""
    import datetime
    from harshal.core.database import query_db
    
    rows = query_db(
        "SELECT role, content, timestamp FROM messages WHERE session_id = ? ORDER BY id ASC", 
        (session_id,)
    )
    if not rows:
        console.print(f"[warning]No messages found in session '{session_id}'.[/warning]")
        return
        
    md_content = f"# 💬 Harshal Chat Session Export: {session_id}\n"
    md_content += f"Exported on: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
    md_content += "This chat transcript was exported and shared from the Harshal AI coding companion.\n\n"
    md_content += "---\n\n"
    
    for row in rows:
        # Ignore system messages or command runner output details if they are too noisy
        if row["role"] == "system":
            continue
        role_emoji = "👤" if row["role"] == "user" else "🤖"
        role_name = "User" if row["role"] == "user" else "Harshal AI"
        md_content += f"### {role_emoji} {role_name} ({row['timestamp']})\n"
        md_content += f"{row['content']}\n\n"
        md_content += "---\n\n"
        
    # Upload using dpaste.org
    url = "https://dpaste.org/api/"
    data = {
        "content": md_content,
        "expiry": "oneweek",
        "title": f"Harshal Session {session_id}"
    }
    encoded_data = urllib.parse.urlencode(data).encode("utf-8")
    req = urllib.request.Request(url, data=encoded_data, method="POST")
    
    try:
        with console.status("[accent]Uploading transcript to dpaste...[/accent]"):
            with urllib.request.urlopen(req, timeout=10) as response:
                paste_url = response.read().decode("utf-8").strip().strip('"').strip("'")
                
        console.print(Panel(
            f"🚀 [bold green]Session shared successfully![/bold green]\n\n"
            f"URL: [cyan underline][link={paste_url}]{paste_url}[/link][/cyan underline]\n"
            f"This link expires in 7 days.",
            title="Chat Session Shared",
            expand=False
        ))
        
        # Display QR code for this URL
        qr(paste_url)
        add_xp("shared_session", 20)
    except Exception as e:
        console.print(f"[danger]Failed to share session: {e}[/danger]")

