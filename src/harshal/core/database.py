import sqlite3
import datetime
from pathlib import Path
from platformdirs import user_data_dir

DB_DIR = Path(user_data_dir("harshal", appauthor=False))
DB_FILE = DB_DIR / "harshal.db"

def get_db_connection():
    DB_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # 1. Notes table (journaling, note keeping)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            content TEXT NOT NULL,
            tags TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # 2. XP events table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS xp_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            event_type TEXT NOT NULL,
            xp_amount INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # 3. Streaks table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS streaks (
            id INTEGER PRIMARY KEY CHECK (id = 1),
            current_streak INTEGER DEFAULT 0,
            last_activity_date TEXT
        )
    """)
    
    # 4. Todos table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS todos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            task TEXT NOT NULL,
            due_date TEXT,
            priority TEXT NOT NULL,
            is_done INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # 5. Sessions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # 6. Messages table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (session_id) REFERENCES sessions (id) ON DELETE CASCADE
        )
    """)
    
    # 7. Safe credentials table (password and API keys vault)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS safe_credentials (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            type TEXT NOT NULL,
            encrypted_secret TEXT NOT NULL,
            salt TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Insert default streak row if not present
    cursor.execute("SELECT COUNT(*) FROM streaks WHERE id = 1")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO streaks (id, current_streak, last_activity_date) VALUES (1, 0, NULL)")
        
    conn.commit()
    conn.close()

def query_db(query: str, args: tuple = (), one: bool = False):
    """Run an SQL query and return rows as dictionaries."""
    init_db()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(query, args)
    rows = cursor.fetchall()
    conn.close()
    
    if not rows:
        return None if one else []
    
    res = [dict(r) for r in rows]
    return res[0] if one else res

def execute_db(query: str, args: tuple = ()):
    """Execute an SQL statement and commit it."""
    init_db()
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute(query, args)
    conn.commit()
    conn.close()

# Bridged XP logic
def add_xp(action: str, xp_gained: int) -> dict:
    """Bridge new commands' add_xp to core.xp.add_xp."""
    from harshal.core.xp import add_xp as core_add_xp, get_streak_info
    
    # Run the core XP addition
    core_res = core_add_xp(action, xp_gained)
    
    # Get current streak info
    streak, _ = get_streak_info()
    
    # Return matched keys for second set of commands
    return {
        "leveled_up": core_res["leveled_up"],
        "old_level": core_res["old_level"],
        "new_level": core_res["new_level"],
        "xp": core_res["xp_in_level"],
        "xp_needed": core_res["xp_needed_for_next"],
        "streak": streak
    }

def get_xp_for_level(level: int) -> int:
    from harshal.core.xp import xp_for_level
    # Return delta for this specific level (cumulative level - cumulative level-1)
    return xp_for_level(level + 1) - xp_for_level(level)

def get_stats() -> dict:
    from harshal.core.xp import get_total_xp, get_level_from_xp, get_streak_info
    total_xp = get_total_xp()
    level, xp, xp_needed = get_level_from_xp(total_xp)
    streak, last_active = get_streak_info()
    
    # Total logged events
    row = query_db("SELECT COUNT(*) as cnt FROM xp_events", one=True)
    total_actions = row["cnt"] if row else 0
    
    # Heatmap count in last 30 days
    rows = query_db("""
        SELECT date(created_at) as act_date, count(*) as count, sum(xp_amount) as daily_xp
        FROM xp_events
        WHERE created_at >= datetime('now', '-30 days')
        GROUP BY act_date
        ORDER BY act_date ASC
    """)
    heatmap_data = {}
    if rows:
        for r in rows:
            heatmap_data[r["act_date"]] = {"count": r["count"], "xp": r["daily_xp"]}
            
    return {
        "level": level,
        "xp": xp,
        "xp_needed": xp_needed,
        "streak": streak,
        "last_active": last_active,
        "total_actions": total_actions,
        "heatmap": heatmap_data
    }
