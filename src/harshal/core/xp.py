from typing import Dict, Any, Tuple, Optional
from datetime import date, timedelta
from harshal.core.database import query_db, execute_db

def xp_for_level(level: int) -> int:
    """Calculates the cumulative XP required to reach the given level."""
    # Triangular numbers formula: 100 * (L - 1) * L // 2
    # L=1: 0, L=2: 100, L=3: 300, L=4: 600, L=5: 1000...
    return 100 * (level - 1) * level // 2

def get_level_from_xp(total_xp: int) -> Tuple[int, int, int]:
    """
    Given total XP, returns a tuple of:
    (current_level, xp_in_current_level, xp_needed_for_next_level)
    """
    if total_xp < 0:
        total_xp = 0
        
    level = 1
    while True:
        next_level_threshold = xp_for_level(level + 1)
        if total_xp < next_level_threshold:
            prev_level_threshold = xp_for_level(level)
            xp_in_current_level = total_xp - prev_level_threshold
            xp_needed_for_next = next_level_threshold - prev_level_threshold
            return level, xp_in_current_level, xp_needed_for_next
        level += 1

def get_total_xp() -> int:
    """Calculates total accumulated XP from all logged events."""
    row = query_db("SELECT SUM(xp_amount) as total FROM xp_events", one=True)
    if row and row["total"] is not None:
        return int(row["total"])
    return 0

def add_xp(event_type: str, xp_amount: int) -> Dict[str, Any]:
    """
    Records an XP event and returns detailed leveling updates.
    Returns:
        Dict: containing old_level, new_level, leveled_up (bool), etc.
    """
    total_xp_before = get_total_xp()
    level_before, _, _ = get_level_from_xp(total_xp_before)

    # Insert the XP event
    execute_db(
        "INSERT INTO xp_events (event_type, xp_amount) VALUES (?, ?)",
        (event_type, xp_amount)
    )

    total_xp_after = total_xp_before + xp_amount
    level_after, current_xp, next_xp_needed = get_level_from_xp(total_xp_after)
    
    leveled_up = level_after > level_before

    return {
        "xp_added": xp_amount,
        "total_xp": total_xp_after,
        "old_level": level_before,
        "new_level": level_after,
        "leveled_up": leveled_up,
        "xp_in_level": current_xp,
        "xp_needed_for_next": next_xp_needed
    }

def get_streak_info() -> Tuple[int, Optional[str]]:
    """Returns (current_streak, last_activity_date)."""
    row = query_db("SELECT current_streak, last_activity_date FROM streaks WHERE id = 1", one=True)
    if row:
        return int(row["current_streak"]), row["last_activity_date"]
    return 0, None

def update_streak() -> Tuple[int, bool]:
    """
    Updates the user's daily check-in streak.
    If last activity was today: no change, returns (streak, False).
    If last activity was yesterday: increments streak, returns (streak, True).
    If last activity was older: resets streak to 1, returns (streak, True).
    """
    current_streak, last_date_str = get_streak_info()
    today = date.today()
    today_str = today.isoformat()
    yesterday_str = (today - timedelta(days=1)).isoformat()

    if last_date_str == today_str:
        # Already logged activity today, streak unchanged
        return current_streak, False

    new_streak = 1
    if last_date_str == yesterday_str:
        # Consecutive day check-in
        new_streak = current_streak + 1
    elif last_date_str is None:
        # First time initializing
        new_streak = 1

    execute_db(
        "UPDATE streaks SET current_streak = ?, last_activity_date = ? WHERE id = 1",
        (new_streak, today_str)
    )
    
    # Award XP for checking in
    add_xp("daily_check_in", 25 * new_streak) # compounding reward!

    return new_streak, True
