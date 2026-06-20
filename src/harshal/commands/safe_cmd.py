import hashlib
import secrets
import typer
from rich.panel import Panel
from rich.table import Table
from harshal.core.console import console
from harshal.core.database import execute_db, query_db, add_xp

app = typer.Typer(help="Secure credentials safe (passwords and API keys)")

def derive_key(master_password: str, salt: bytes) -> bytes:
    """Derive a 256-bit encryption key from the master password using PBKDF2."""
    return hashlib.pbkdf2_hmac('sha256', master_password.encode('utf-8'), salt, 100000)

def encrypt_payload(payload: str, key: bytes, salt: bytes) -> str:
    """Encrypt payload using a custom SHA-256 block-counter stream cipher."""
    data = payload.encode('utf-8')
    encrypted = bytearray()
    block_idx = 0
    for i in range(0, len(data), 32):
        block = data[i:i+32]
        # Hash (key + salt + block index) to produce a 32-byte keystream block
        h = hashlib.sha256(key + salt + block_idx.to_bytes(4, 'big')).digest()
        for b, k in zip(block, h):
            encrypted.append(b ^ k)
        block_idx += 1
    return encrypted.hex()

def decrypt_payload(ciphertext_hex: str, key: bytes, salt: bytes) -> str:
    """Decrypt payload using the custom SHA-256 block-counter stream cipher."""
    data = bytes.fromhex(ciphertext_hex)
    decrypted = bytearray()
    block_idx = 0
    for i in range(0, len(data), 32):
        block = data[i:i+32]
        h = hashlib.sha256(key + salt + block_idx.to_bytes(4, 'big')).digest()
        for b, k in zip(block, h):
            decrypted.append(b ^ k)
        block_idx += 1
    return decrypted.decode('utf-8')

def check_and_unlock_vault() -> str:
    """
    Checks if a vault master password has been configured.
    If not, guides the user through setting one up.
    If yes, prompts for the master password, verifies it, and returns the password string.
    """
    row = query_db("SELECT encrypted_secret, salt FROM safe_credentials WHERE name = ?", ("__vault_verifier__",), one=True)
    
    if not row:
        console.print(Panel(
            "[bold yellow]🔒 Harshal Credentials Safe Vault Setup[/bold yellow]\n\n"
            "This is your first time using the safe vault. Please set up a strong Master Password.\n"
            "This password will be used to encrypt and decrypt all credentials. [bold red]Do not forget it![/bold red]",
            title="Safe Initialization",
            border_style="yellow",
            expand=False
        ))
        
        master_pwd = typer.prompt("Enter a new vault Master Password/PIN", hide_input=True).strip()
        if not master_pwd:
            console.print("[danger]Error: Master password cannot be empty.[/danger]")
            raise typer.Exit(1)
            
        confirm_pwd = typer.prompt("Confirm new Master Password/PIN", hide_input=True).strip()
        if master_pwd != confirm_pwd:
            console.print("[danger]Error: Master passwords do not match.[/danger]")
            raise typer.Exit(1)
            
        # Set up verifier record
        salt = secrets.token_bytes(16)
        key = derive_key(master_pwd, salt)
        
        payload = "VERIFY:VAULT_UNLOCKED"
        encrypted_secret = encrypt_payload(payload, key, salt)
        
        try:
            execute_db(
                "INSERT INTO safe_credentials (name, type, encrypted_secret, salt) VALUES (?, ?, ?, ?)",
                ("__vault_verifier__", "system", encrypted_secret, salt.hex())
            )
            console.print("[success]✓ Vault Master Password set up successfully![/success]")
            add_xp("setup_vault", 20)
            return master_pwd
        except Exception as e:
            console.print(f"[danger]Failed to setup vault verifier: {e}[/danger]")
            raise typer.Exit(1)
            
    # Vault exists, prompt for master password
    master_pwd = typer.prompt("Enter vault Master Password/PIN", hide_input=True).strip()
    if not master_pwd:
        console.print("[danger]Error: Master password cannot be empty.[/danger]")
        raise typer.Exit(1)
        
    salt = bytes.fromhex(row["salt"])
    key = derive_key(master_pwd, salt)
    
    try:
        decrypted = decrypt_payload(row["encrypted_secret"], key, salt)
        if decrypted == "VERIFY:VAULT_UNLOCKED":
            return master_pwd
        else:
            raise ValueError("Verification failed")
    except Exception:
        console.print("[bold danger]Error: Incorrect master password/PIN. Access Denied.[/bold danger]")
        raise typer.Exit(1)

@app.command("store")
def store(
    name: str = typer.Option(None, "--name", "-n", help="Name of the credential (e.g. 'Github API')"),
    cred_type: str = typer.Option(None, "--type", "-t", help="Type of credential (password / api_key / token / other)")
):
    """Securely store a credential (password, API key, token)."""
    # Unlock vault first
    master_pwd = check_and_unlock_vault()
    
    if not name:
        name = typer.prompt("Enter credential name (e.g., 'Github API')").strip()
    if not name:
        console.print("[danger]Error: Credential name cannot be empty.[/danger]")
        raise typer.Exit(1)
        
    if name == "__vault_verifier__":
        console.print("[danger]Error: Reserved credential name.[/danger]")
        raise typer.Exit(1)
        
    # Check if name already exists
    existing = query_db("SELECT id FROM safe_credentials WHERE name = ?", (name,), one=True)
    if existing:
        console.print(f"[danger]Error: A credential with the name '{name}' already exists.[/danger]")
        raise typer.Exit(1)
        
    if not cred_type:
        cred_type = typer.prompt("Select type (password / api_key / token / other)", default="password").strip().lower()
        
    secret = typer.prompt("Enter the secret/password", hide_input=True).strip()
    if not secret:
        console.print("[danger]Error: Secret cannot be empty.[/danger]")
        raise typer.Exit(1)
        
    # Encrypt with individual salt derived from the verified master password
    salt = secrets.token_bytes(16)
    key = derive_key(master_pwd, salt)
    
    payload = f"VERIFY:{secret}"
    encrypted_secret = encrypt_payload(payload, key, salt)
    
    # Store in DB
    try:
        execute_db(
            "INSERT INTO safe_credentials (name, type, encrypted_secret, salt) VALUES (?, ?, ?, ?)",
            (name, cred_type, encrypted_secret, salt.hex())
        )
        console.print(f"[success]Successfully stored credential '{name}'![/success]")
        add_xp("store_credential", 15)
    except Exception as e:
        console.print(f"[danger]Failed to store credential: {e}[/danger]")

@app.command("list")
def list_credentials():
    """List all stored credential names and types."""
    # Check if vault exists
    row = query_db("SELECT id FROM safe_credentials WHERE name = ?", ("__vault_verifier__",), one=True)
    if not row:
        console.print("[info]No credentials stored in the safe yet. Use `harshal safe store` to add one.[/info]")
        return
        
    # Exclude system verifier record
    rows = query_db("SELECT name, type, created_at FROM safe_credentials WHERE name != '__vault_verifier__' ORDER BY name ASC")
    
    if not rows:
        console.print("[info]No credentials stored in the safe yet. Use `harshal safe store` to add one.[/info]")
        return
        
    table = Table(title="Credentials Safe Vault", border_style="magenta", show_header=True)
    table.add_column("Index", style="cyan")
    table.add_column("Credential Name", style="bold green")
    table.add_column("Type", style="cyan")
    table.add_column("Created At", style="dim")
    
    for idx, row in enumerate(rows, 1):
        table.add_row(str(idx), row["name"], row["type"].upper(), row["created_at"])
        
    console.print(table)
    add_xp("list_credentials", 5)

@app.command("get")
def get_credential(
    name: str = typer.Argument(None, help="Name of the credential to retrieve")
):
    """Retrieve and decrypt a stored credential."""
    # Check if vault exists
    row_verifier = query_db("SELECT id FROM safe_credentials WHERE name = ?", ("__vault_verifier__",), one=True)
    if not row_verifier:
        console.print("[info]No credentials stored in the safe yet.[/info]")
        return
        
    # Unlock vault first
    master_pwd = check_and_unlock_vault()
    
    if not name:
        # Prompt from list
        rows = query_db("SELECT name FROM safe_credentials WHERE name != '__vault_verifier__' ORDER BY name ASC")
        if not rows:
            console.print("[info]No credentials stored in the safe yet.[/info]")
            return
            
        console.print("\n[bold yellow]Available Credentials:[/bold yellow]")
        for idx, row in enumerate(rows, 1):
            console.print(f"  [{idx}] {row['name']}")
        
        sel = typer.prompt("Select credential index to get").strip()
        try:
            idx = int(sel)
            if 1 <= idx <= len(rows):
                name = rows[idx - 1]["name"]
            else:
                console.print("[warning]Index out of range.[/warning]")
                return
        except ValueError:
            console.print("[danger]Invalid index.[/danger]")
            return
            
    row = query_db("SELECT type, encrypted_secret, salt FROM safe_credentials WHERE name = ?", (name,), one=True)
    if not row:
        console.print(f"[danger]Error: Credential '{name}' not found.[/danger]")
        return
        
    salt = bytes.fromhex(row["salt"])
    key = derive_key(master_pwd, salt)
    
    try:
        decrypted = decrypt_payload(row["encrypted_secret"], key, salt)
        if not decrypted.startswith("VERIFY:"):
            raise ValueError("Verification failed")
            
        secret = decrypted[7:]
        
        # Display secret or copy to clipboard
        try:
            import pyperclip
            pyperclip.copy(secret)
            console.print(Panel(
                f"[success]✓ Decrypted credential '{name}' successfully![/success]\n\n"
                f"[bold green]The secret has been copied to your clipboard.[/bold green]\n"
                f"[dim]Paste it where needed. For security, it was not printed in the terminal.[/dim]",
                title="Secure Credentials Safe",
                border_style="green",
                expand=False
            ))
        except ImportError:
            console.print(Panel(
                f"[success]✓ Decrypted credential '{name}' successfully![/success]\n\n"
                f"Secret: [bold highlight]{secret}[/bold highlight]\n\n"
                f"[dim]Tip: Install 'pyperclip' to automatically copy secrets to clipboard without printing them.[/dim]",
                title="Secure Credentials Safe",
                border_style="green",
                expand=False
            ))
            
        add_xp("get_credential", 10)
    except Exception:
        console.print("[bold danger]Error: Incorrect master password/PIN or corrupted database entry.[/bold danger]")

@app.command("delete")
def delete(
    name: str = typer.Argument(None, help="Name of the credential to delete")
):
    """Delete a credential from the safe."""
    # Check if vault exists
    row_verifier = query_db("SELECT id FROM safe_credentials WHERE name = ?", ("__vault_verifier__",), one=True)
    if not row_verifier:
        console.print("[info]No credentials stored in the safe yet.[/info]")
        return
        
    # Unlock vault first
    master_pwd = check_and_unlock_vault()
    
    if not name:
        name = typer.prompt("Enter credential name to delete").strip()
        
    if name == "__vault_verifier__":
        console.print("[danger]Error: Cannot delete vault system verifier record.[/danger]")
        return
        
    row = query_db("SELECT id FROM safe_credentials WHERE name = ?", (name,), one=True)
    if not row:
        console.print(f"[danger]Error: Credential '{name}' not found.[/danger]")
        return
        
    confirm = typer.confirm(f"Are you sure you want to permanently delete the credential '{name}'?", default=False)
    if confirm:
        execute_db("DELETE FROM safe_credentials WHERE name = ?", (name,))
        console.print(f"[success]Deleted credential '{name}' successfully.[/success]")
        add_xp("delete_credential", 5)
    else:
        console.print("[info]Delete cancelled.[/info]")

@app.callback(invoke_without_command=True)
def safe_callback(ctx: typer.Context):
    """Secure credentials safe (passwords and API keys). Run without arguments to list credentials."""
    if ctx.invoked_subcommand is None:
        list_credentials()
