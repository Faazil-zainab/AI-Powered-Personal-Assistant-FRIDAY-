"""memory.py
Local SQLite memory and reminder storage for FRIDAY.
"""

import os
import sqlite3
from datetime import datetime


DB_PATH = os.path.join(os.path.dirname(__file__), "memory.db")


def _connect():
    """Create a SQLite connection."""
    return sqlite3.connect(DB_PATH)


def init_db() -> None:
    """Create required tables if they do not exist."""
    conn = _connect()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS memory_items (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS reminders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task TEXT NOT NULL,
                remind_at TEXT NOT NULL,
                created_at TEXT NOT NULL,
                triggered INTEGER NOT NULL DEFAULT 0
            )
            """
        )
        conn.commit()
    finally:
        conn.close()


def save_memory(key: str, value: str) -> None:
    """Insert or update a memory key/value pair."""
    init_db()
    conn = _connect()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO memory_items (key, value, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(key)
            DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at
            """,
            (key.strip().lower(), value.strip(), datetime.now().isoformat()),
        )
        conn.commit()
    finally:
        conn.close()


def get_memory(key: str):
    """Get saved value for a key or None."""
    init_db()
    conn = _connect()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT value FROM memory_items WHERE key = ?",
            (key.strip().lower(),),
        )
        row = cursor.fetchone()
        return row[0] if row else None
    finally:
        conn.close()


def add_reminder(task: str, remind_at_iso: str) -> int:
    """Store a reminder and return its database id."""
    init_db()
    conn = _connect()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO reminders (task, remind_at, created_at, triggered)
            VALUES (?, ?, ?, 0)
            """,
            (task.strip(), remind_at_iso, datetime.now().isoformat()),
        )
        conn.commit()
        return cursor.lastrowid
    finally:
        conn.close()


def get_due_reminders(now_iso: str):
    """Return reminders that are due and not triggered yet."""
    init_db()
    conn = _connect()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT id, task, remind_at
            FROM reminders
            WHERE triggered = 0 AND remind_at <= ?
            ORDER BY remind_at ASC
            """,
            (now_iso,),
        )
        return cursor.fetchall()
    finally:
        conn.close()


def mark_reminder_triggered(reminder_id: int) -> None:
    """Mark reminder as triggered."""
    init_db()
    conn = _connect()
    try:
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE reminders SET triggered = 1 WHERE id = ?",
            (reminder_id,),
        )
        conn.commit()
    finally:
        conn.close()


# Initialize database on module import so memory.db is created.
init_db()
