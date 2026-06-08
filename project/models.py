"""
models.py - Database access layer for query history
"""

from database import get_connection


def save_query(question: str, sql_query: str, executed: bool = False) -> int:
    """Persist a generated query and return its new ID."""
    conn = get_connection()
    cur = conn.execute(
        "INSERT INTO query_history (question, sql_query, executed) VALUES (?, ?, ?)",
        (question, sql_query, int(executed)),
    )
    conn.commit()
    new_id = cur.lastrowid
    conn.close()
    return new_id


def mark_executed(query_id: int):
    """Flag a history record as executed."""
    conn = get_connection()
    conn.execute("UPDATE query_history SET executed = 1 WHERE id = ?", (query_id,))
    conn.commit()
    conn.close()


def get_history(limit: int = 50, search: str = "") -> list:
    """Return recent query history, optionally filtered by a search term."""
    conn = get_connection()
    if search:
        rows = conn.execute(
            """SELECT id, question, sql_query, executed, created_at
               FROM query_history
               WHERE question LIKE ? OR sql_query LIKE ?
               ORDER BY created_at DESC LIMIT ?""",
            (f"%{search}%", f"%{search}%", limit),
        ).fetchall()
    else:
        rows = conn.execute(
            """SELECT id, question, sql_query, executed, created_at
               FROM query_history
               ORDER BY created_at DESC LIMIT ?""",
            (limit,),
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_history_item(query_id: int):
    """Remove a single history entry."""
    conn = get_connection()
    conn.execute("DELETE FROM query_history WHERE id = ?", (query_id,))
    conn.commit()
    conn.close()


def clear_history():
    """Wipe all query history."""
    conn = get_connection()
    conn.execute("DELETE FROM query_history")
    conn.commit()
    conn.close()
