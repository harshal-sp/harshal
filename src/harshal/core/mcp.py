import json
import os
import sys
import subprocess
import threading
import queue
import time
from pathlib import Path
from typing import Dict, Any, List, Optional
from platformdirs import user_config_dir

CONFIG_DIR = Path(user_config_dir("harshal", appauthor=False))
MCP_CONFIG_FILE = CONFIG_DIR / "mcp_config.json"

DEFAULT_MCP_CONFIG = {
    "mcpServers": {
        # Placeholders/defaults or active servers can be configured here
    }
}

class MCPServerSession:
    """Manages a single MCP server connection over stdin/stdout."""
    
    def __init__(self, name: str, command: str, args: List[str], env: Optional[Dict[str, str]] = None):
        self.name = name
        self.command = command
        self.args = args
        # Merge system env with custom config env
        self.env = os.environ.copy()
        if env:
            self.env.update(env)
            
        self.process: Optional[subprocess.Popen] = None
        self.stdout_thread: Optional[threading.Thread] = None
        self.stderr_thread: Optional[threading.Thread] = None
        self.response_queue = queue.Queue()
        self.next_id = 1
        self.pending_requests: Dict[int, queue.Queue] = {}
        self.lock = threading.Lock()
        self.is_running = False
        
    def start(self) -> bool:
        """Launch the server process and start reader threads."""
        try:
            # On Windows, prevent cmd window from popping up
            startupinfo = None
            if sys.platform == "win32":
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                
            # On Windows, commands like npx need shell=True to run batch files (.cmd/.bat)
            use_shell = sys.platform == "win32"
            self.process = subprocess.Popen(
                [self.command] + self.args,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=self.env,
                text=True,
                bufsize=1, # Line buffered
                startupinfo=startupinfo,
                shell=use_shell
            )
            
            self.is_running = True
            
            # Start reader threads
            self.stdout_thread = threading.Thread(target=self._read_stdout, daemon=True)
            self.stdout_thread.start()
            
            self.stderr_thread = threading.Thread(target=self._read_stderr, daemon=True)
            self.stderr_thread.start()
            
            # Perform initialize handshake
            if not self._initialize_handshake():
                self.stop()
                return False
                
            return True
        except Exception as e:
            # print(f"Failed to start MCP server '{self.name}': {e}", file=sys.stderr)
            return False
            
    def stop(self) -> None:
        """Gracefully terminate the server process."""
        self.is_running = False
        if self.process:
            try:
                self.process.terminate()
                self.process.wait(timeout=2)
            except Exception:
                try:
                    self.process.kill()
                except Exception:
                    pass
            self.process = None
            
    def _read_stdout(self) -> None:
        """Thread worker to read JSON-RPC messages from the server's stdout."""
        while self.is_running and self.process and self.process.stdout:
            try:
                line = self.process.stdout.readline()
                if not line:
                    break
                    
                line = line.strip()
                if not line:
                    continue
                    
                message = json.loads(line)
                
                # Check if it's a response
                if "id" in message:
                    msg_id = message["id"]
                    with self.lock:
                        if msg_id in self.pending_requests:
                            self.pending_requests[msg_id].put(message)
                # Or notifications / requests from server
                else:
                    # Log or handle server request
                    pass
            except Exception:
                break
                
    def _read_stderr(self) -> None:
        """Thread worker to read diagnostics logs from the server's stderr."""
        while self.is_running and self.process and self.process.stderr:
            try:
                line = self.process.stderr.readline()
                if not line:
                    break
                # Optional: log server's stderr to local diagnostics log file
            except Exception:
                break
                
    def send_request(self, method: str, params: Optional[Dict[str, Any]] = None, timeout: float = 10.0) -> Optional[Dict[str, Any]]:
        """Send a JSON-RPC request and wait for a response."""
        if not self.process or not self.process.stdin:
            return None
            
        with self.lock:
            req_id = self.next_id
            self.next_id += 1
            res_queue = queue.Queue()
            self.pending_requests[req_id] = res_queue
            
        payload = {
            "jsonrpc": "2.0",
            "id": req_id,
            "method": method,
            "params": params or {}
        }
        
        try:
            self.process.stdin.write(json.dumps(payload) + "\n")
            self.process.stdin.flush()
        except Exception:
            with self.lock:
                self.pending_requests.pop(req_id, None)
            return None
            
        try:
            response = res_queue.get(timeout=timeout)
            return response
        except queue.Empty:
            return None
        finally:
            with self.lock:
                self.pending_requests.pop(req_id, None)
                
    def send_notification(self, method: str, params: Optional[Dict[str, Any]] = None) -> None:
        """Send a JSON-RPC notification (no response expected)."""
        if not self.process or not self.process.stdin:
            return
            
        payload = {
            "jsonrpc": "2.0",
            "method": method,
            "params": params or {}
        }
        
        try:
            self.process.stdin.write(json.dumps(payload) + "\n")
            self.process.stdin.flush()
        except Exception:
            pass
            
    def _initialize_handshake(self) -> bool:
        """Perform MCP initialize handshake."""
        params = {
            "protocolVersion": "2024-11-05",
            "capabilities": {},
            "clientInfo": {
                "name": "harshal-companion-client",
                "version": "0.1.0"
            }
        }
        
        res = self.send_request("initialize", params, timeout=5.0)
        if not res or "result" not in res:
            return False
            
        # Send initialized notification
        self.send_notification("notifications/initialized")
        return True
        
    def list_tools(self) -> List[Dict[str, Any]]:
        """Query the list of tools from this server."""
        res = self.send_request("tools/list", timeout=5.0)
        if not res or "result" not in res:
            return []
        return res["result"].get("tools", [])
        
    def call_tool(self, name: str, arguments: Dict[str, Any]) -> str:
        """Invoke a tool on the server and return a text summary."""
        params = {
            "name": name,
            "arguments": arguments
        }
        
        res = self.send_request("tools/call", params, timeout=30.0)
        if not res:
            return "Error: MCP Server did not respond within the timeout."
            
        if "error" in res:
            err = res["error"]
            return f"Error: MCP Server returned error code {err.get('code')}: {err.get('message')}"
            
        result = res.get("result", {})
        content = result.get("content", [])
        
        text_outputs = []
        for item in content:
            if item.get("type") == "text":
                text_outputs.append(item.get("text", ""))
            elif item.get("type") == "image":
                text_outputs.append("[Image data returned]")
                
        if not text_outputs:
            return "Tool completed successfully with no output."
            
        return "\n".join(text_outputs)


class MCPManager:
    """Manages all configured MCP servers and their connections."""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls, *args, **kwargs):
        with cls._lock:
            if not cls._instance:
                cls._instance = super(MCPManager, cls).__new__(cls)
                cls._instance._initialized = False
            return cls._instance
            
    def __init__(self):
        if self._initialized:
            return
        self.sessions: Dict[str, MCPServerSession] = {}
        self.config_path = MCP_CONFIG_FILE
        self._initialized = True
        
    def load_config(self) -> dict:
        """Load configured MCP servers from config file."""
        if not self.config_path.exists():
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(DEFAULT_MCP_CONFIG, f, indent=4)
            return DEFAULT_MCP_CONFIG
            
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return DEFAULT_MCP_CONFIG
            
    def save_config(self, config: dict) -> None:
        """Save MCP servers to config file."""
        try:
            self.config_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_path, "w", encoding="utf-8") as f:
                json.dump(config, f, indent=4)
        except Exception:
            pass
            
    def start_all(self) -> None:
        """Start all configured MCP servers."""
        config = self.load_config()
        servers = config.get("mcpServers", {})
        
        for name, s_config in servers.items():
            if name in self.sessions:
                continue
                
            cmd = s_config.get("command")
            args = s_config.get("args", [])
            env = s_config.get("env")
            
            if not cmd:
                continue
                
            session = MCPServerSession(name, cmd, args, env)
            if session.start():
                self.sessions[name] = session
                
    def stop_all(self) -> None:
        """Shutdown all MCP servers."""
        for name, session in list(self.sessions.items()):
            session.stop()
            self.sessions.pop(name, None)
            
    def get_all_tools(self) -> List[Dict[str, Any]]:
        """Fetch tools from all running MCP servers and tag them with their server name."""
        all_tools = []
        for server_name, session in self.sessions.items():
            try:
                tools = session.list_tools()
                for tool in tools:
                    # Prefix the tool name with server name to avoid collisions
                    # e.g., weather_get_forecast
                    tool_copy = tool.copy()
                    tool_copy["original_name"] = tool["name"]
                    tool_copy["name"] = f"mcp_{server_name}_{tool['name']}"
                    tool_copy["server_name"] = server_name
                    all_tools.append(tool_copy)
            except Exception:
                pass
        return all_tools
        
    def call_tool(self, tagged_name: str, arguments: Dict[str, Any]) -> str:
        """Route a tagged tool call to the correct MCP server."""
        for server_name, session in self.sessions.items():
            prefix = f"mcp_{server_name}_"
            if tagged_name.startswith(prefix):
                original_name = tagged_name[len(prefix):]
                return session.call_tool(original_name, arguments)
        return f"Error: No active MCP server matches tool name '{tagged_name}'."
