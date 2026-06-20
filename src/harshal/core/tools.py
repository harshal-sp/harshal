import urllib.request
import json
from typing import Dict, Any, List
from harshal.core.database import execute_db, query_db
from harshal.core.platform_utils import get_system_info, read_clipboard, write_clipboard

def get_weather(city: str) -> str:
    """Fetch current weather for a city using wttr.in (no dependencies)."""
    try:
        # Use wttr.in with formatting (format=3 gives: "City: Temp Weather")
        url = f"https://wttr.in/{urllib.parse.quote(city)}?format=3"
        req = urllib.request.Request(url, headers={"User-Agent": "curl/7.64.1"})
        with urllib.request.urlopen(req, timeout=4) as response:
            weather_text = response.read().decode("utf-8").strip()
            if "page not found" in weather_text.lower() or "error" in weather_text.lower():
                return f"Could not find weather for city '{city}'."
            return weather_text
    except Exception as e:
        return f"Weather service temporarily unavailable for '{city}'. Error: {str(e)}"

def add_todo(task: str, due_date: str = None, priority: str = "medium") -> str:
    """Adds a new todo task."""
    try:
        execute_db(
            "INSERT INTO todos (task, due_date, priority, is_done) VALUES (?, ?, ?, 0)",
            (task, due_date, priority.lower())
        )
        return f"Successfully added todo: '{task}' (Priority: {priority}, Due: {due_date or 'None'})"
    except Exception as e:
        return f"Failed to add todo. Error: {str(e)}"

def list_todos() -> str:
    """Lists all active todo tasks."""
    try:
        rows = query_db("SELECT id, task, due_date, priority FROM todos WHERE is_done = 0")
        if not rows:
            return "No pending todos found."
        
        result = ["Pending Todos:"]
        for row in rows:
            due = f" [Due: {row['due_date']}]" if row['due_date'] else ""
            result.append(f"- [{row['id']}] {row['task']} (Priority: {row['priority']}){due}")
        return "\n".join(result)
    except Exception as e:
        return f"Failed to list todos. Error: {str(e)}"

def add_note(content: str, tags: str = None) -> str:
    """Creates a quick note as a markdown file."""
    try:
        from harshal.core.notes_store import add_note as store_add_note
        tag_list = [t.strip() for t in tags.split(",") if t.strip()] if tags else []
        filepath = store_add_note(content, tag_list)
        return f"Successfully saved note: {filepath.name}"
    except Exception as e:
        return f"Failed to save note. Error: {str(e)}"

def get_system_status() -> str:
    """Get CPU, RAM and Disk status."""
    try:
        info = get_system_info()
        ram_gb = info["ram_total"] / (1024**3)
        ram_used_gb = info["ram_used"] / (1024**3)
        disk_gb = info["disk_total"] / (1024**3)
        disk_used_gb = info["disk_used"] / (1024**3)
        
        return (
            f"OS: {info['os']}\n"
            f"CPU Usage: {info['cpu_usage']}%\n"
            f"RAM Usage: {ram_used_gb:.2f} GB / {ram_gb:.2f} GB ({info['ram_percent']}%)\n"
            f"Disk Usage: {disk_used_gb:.2f} GB / {disk_gb:.2f} GB ({info['disk_percent']}%)\n"
        )
    except Exception as e:
        return f"Failed to retrieve system status. Error: {str(e)}"

def get_clipboard() -> str:
    """Reads content from clipboard."""
    try:
        content = read_clipboard()
        if not content:
            return "Clipboard is empty."
        return f"Clipboard Content:\n{content}"
    except Exception as e:
        return f"Failed to read clipboard. Error: {str(e)}"

def set_clipboard(text: str) -> str:
    """Writes text to clipboard."""
    try:
        success = write_clipboard(text)
        if success:
            return "Successfully copied text to clipboard."
        return "Failed to copy text to clipboard."
    except Exception as e:
        return f"Failed to write clipboard. Error: {str(e)}"

# litellm schemas for the functions
TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Fetch the live weather condition for any city.",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "Name of the city, e.g., Bengaluru, Paris, New York"
                    }
                },
                "required": ["city"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "add_todo",
            "description": "Create a new todo task.",
            "parameters": {
                "type": "object",
                "properties": {
                    "task": {
                        "type": "string",
                        "description": "The description of the task."
                    },
                    "due_date": {
                        "type": "string",
                        "description": "Due date, e.g. 'YYYY-MM-DD', 'today', 'tomorrow'."
                    },
                    "priority": {
                        "type": "string",
                        "description": "Task priority level: high, medium, low."
                    }
                },
                "required": ["task"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "list_todos",
            "description": "Retrieve all current pending todo tasks.",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "add_note",
            "description": "Create a new note with optional tags.",
            "parameters": {
                "type": "object",
                "properties": {
                    "content": {
                        "type": "string",
                        "description": "Content of the note."
                    },
                    "tags": {
                        "type": "string",
                        "description": "Comma-separated list of tags."
                    }
                },
                "required": ["content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_system_status",
            "description": "Get active system parameters (CPU, Memory, Disk, OS).",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_clipboard",
            "description": "Get current text contents of the clipboard.",
            "parameters": {
                "type": "object",
                "properties": {}
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "set_clipboard",
            "description": "Copy a text snippet to the clipboard.",
            "parameters": {
                "type": "object",
                "properties": {
                    "text": {
                        "type": "string",
                        "description": "Text to copy."
                    }
                },
                "required": ["text"]
            }
        }
    }
]

def get_active_tool_schemas() -> list:
    """Return all tool schemas, including base schemas and active MCP tools."""
    from harshal.core.mcp import MCPManager
    mcp_mgr = MCPManager()
    
    # Start with standard schemas
    schemas = list(TOOL_SCHEMAS)
    
    # Append running MCP tools
    try:
        mcp_tools = mcp_mgr.get_all_tools()
        for tool in mcp_tools:
            schemas.append({
                "type": "function",
                "function": {
                    "name": tool["name"],
                    "description": f"[{tool['server_name'].upper()}] {tool.get('description', '')}",
                    "parameters": tool.get("inputSchema", {
                        "type": "object",
                        "properties": {}
                    })
                }
            })
    except Exception:
        pass
        
    return schemas

def execute_tool(name: str, arguments: dict) -> str:
    """Executes a tool function by name with parsed arguments."""
    try:
        # Route to MCP Manager if it is an MCP tool
        if name.startswith("mcp_"):
            from harshal.core.mcp import MCPManager
            mcp_mgr = MCPManager()
            return mcp_mgr.call_tool(name, arguments)
            
        if name == "get_weather":
            return get_weather(arguments.get("city"))
        elif name == "add_todo":
            return add_todo(
                arguments.get("task"), 
                arguments.get("due_date"), 
                arguments.get("priority", "medium")
            )
        elif name == "list_todos":
            return list_todos()
        elif name == "add_note":
            return add_note(arguments.get("content"), arguments.get("tags"))
        elif name == "get_system_status":
            return get_system_status()
        elif name == "get_clipboard":
            return get_clipboard()
        elif name == "set_clipboard":
            return set_clipboard(arguments.get("text"))
        else:
            return f"Error: Tool '{name}' not found."
    except Exception as e:
        return f"Error executing tool '{name}': {str(e)}"

