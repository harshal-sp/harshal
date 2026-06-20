from typing import List, Dict, Any, Optional
from datetime import datetime
from harshal.core.database import query_db, execute_db

class ChatMemory:
    def __init__(self, session_id: str):
        self.session_id = session_id
        self._ensure_session_exists()

    def _ensure_session_exists(self) -> None:
        """Create a default session name if this session doesn't exist in DB."""
        session = query_db("SELECT id FROM sessions WHERE id = ?", (self.session_id,), one=True)
        if not session:
            name = f"Session {datetime.now().strftime('%Y-%m-%d %H:%M')}"
            execute_db(
                "INSERT INTO sessions (id, name) VALUES (?, ?)",
                (self.session_id, name)
            )

    @classmethod
    def list_all_sessions(cls) -> List[Dict[str, Any]]:
        """Retrieve all chat sessions from database."""
        rows = query_db("SELECT id, name, created_at FROM sessions ORDER BY created_at DESC")
        return [dict(row) for row in rows]

    @classmethod
    def delete_session(cls, session_id: str) -> None:
        """Delete a chat session and all its associated messages."""
        execute_db("DELETE FROM sessions WHERE id = ?", (session_id,))

    def add_message(self, role: str, content: str) -> None:
        """Save a new chat message to database."""
        execute_db(
            "INSERT INTO messages (session_id, role, content) VALUES (?, ?, ?)",
            (self.session_id, role, content)
        )

    def load_raw_history(self, limit: int = 50) -> List[Dict[str, str]]:
        """Load recent messages from database (ordered chronologically)."""
        rows = query_db(
            "SELECT role, content FROM messages WHERE session_id = ? ORDER BY id DESC LIMIT ?",
            (self.session_id, limit)
        )
        # Reverse because query fetched DESC (newest first)
        messages = [{"role": row["role"], "content": row["content"]} for row in reversed(rows)]
        return messages

    def get_messages_for_llm(self, max_tokens: int = 3000) -> List[Dict[str, str]]:
        """
        Retrieves message history applying a sliding window.
        Estimates token size (characters / 4) and truncates older messages 
        when they exceed the token budget.
        """
        # Fetch a reasonable upper limit of messages to start with
        rows = query_db(
            "SELECT role, content FROM messages WHERE session_id = ? ORDER BY id DESC LIMIT 100",
            (self.session_id,)
        )
        
        selected_messages = []
        token_count = 0
        
        # Iterate backwards from newest to oldest
        for row in rows:
            content = row["content"]
            # Estimate tokens: length / 4 is a standard, robust fallback
            estimated_tokens = max(1, len(content) // 4)
            
            # Check if this message fits within limits
            if token_count + estimated_tokens > max_tokens:
                break
                
            selected_messages.append({"role": row["role"], "content": content})
            token_count += estimated_tokens
            
        # Return in correct chronological order
        return list(reversed(selected_messages))

    def clear(self) -> None:
        """Clear all messages from this session."""
        execute_db("DELETE FROM messages WHERE session_id = ?", (self.session_id,))
