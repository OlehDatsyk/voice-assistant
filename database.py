"""
database.py
============
SQLite persistence layer (infrastructure).

Uses the Python standard library `sqlite3` module only - no ORM, no extra
dependency - to keep the repository lightweight. Provides a small connection
helper plus schema initialization. All access is synchronous; the API layer
offloads calls to a threadpool via `fastapi.concurrency.run_in_threadpool` so
the event loop is never blocked.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from config import settings
from logger import get_logger

logger = get_logger("database")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL DEFAULT 'New Conversation',
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('system', 'user', 'assistant')),
    content TEXT NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (conversation_id) REFERENCES conversations (id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_messages_conversation_id ON messages (conversation_id);
"""


def get_connection() -> sqlite3.Connection:
    """Create a new SQLite connection with sane defaults (row factory, FKs)."""
    db_path: Path = settings.database_full_path
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON;")
    return connection


@contextmanager
def get_cursor() -> Iterator[sqlite3.Cursor]:
    """Context manager yielding a cursor and committing/rolling back automatically."""
    connection = get_connection()
    try:
        cursor = connection.cursor()
        yield cursor
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db() -> None:
    """Create tables if they do not already exist. Safe to call on every startup."""
    with get_cursor() as cursor:
        cursor.executescript(_SCHEMA)
    logger.info("Database ready at %s", settings.database_full_path)
