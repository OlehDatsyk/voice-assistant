"""
repository.py
=============
Data-access layer for conversations and messages.

Isolates every raw SQL statement in one place so `conversation_service.py`
(application layer) never has to know about SQLite. Swapping storage engines
later only requires rewriting this file.
"""

from __future__ import annotations

import sqlite3
import uuid
from datetime import UTC, datetime

from database import get_cursor
from logger import get_logger
from schemas import Conversation, ConversationSummary, Message, MessageRole

logger = get_logger("repository")


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _row_to_message(row: sqlite3.Row) -> Message:
    return Message(
        id=row["id"],
        conversation_id=row["conversation_id"],
        role=MessageRole(row["role"]),
        content=row["content"],
        created_at=row["created_at"],
    )


class ConversationRepository:
    """CRUD operations for conversations and their messages."""

    # -- Conversations -------------------------------------------------------
    def create_conversation(self, title: str = "New Conversation") -> Conversation:
        conversation_id = str(uuid.uuid4())
        timestamp = _now()
        with get_cursor() as cursor:
            cursor.execute(
                "INSERT INTO conversations (id, title, created_at, updated_at) "
                "VALUES (?, ?, ?, ?)",
                (conversation_id, title, timestamp, timestamp),
            )
        logger.info("Created conversation %s", conversation_id)
        return Conversation(
            id=conversation_id,
            title=title,
            created_at=timestamp,
            updated_at=timestamp,
            messages=[],
        )

    def get_conversation(self, conversation_id: str) -> Conversation | None:
        with get_cursor() as cursor:
            cursor.execute(
                "SELECT * FROM conversations WHERE id = ?", (conversation_id,)
            )
            row = cursor.fetchone()
            if row is None:
                return None
            cursor.execute(
                "SELECT * FROM messages WHERE conversation_id = ? ORDER BY id ASC",
                (conversation_id,),
            )
            messages = [_row_to_message(message_row) for message_row in cursor.fetchall()]
        return Conversation(
            id=row["id"],
            title=row["title"],
            created_at=row["created_at"],
            updated_at=row["updated_at"],
            messages=messages,
        )

    def list_conversations(self) -> list[ConversationSummary]:
        with get_cursor() as cursor:
            cursor.execute(
                """
                SELECT c.id, c.title, c.created_at, c.updated_at,
                       COUNT(m.id) AS message_count
                FROM conversations c
                LEFT JOIN messages m ON m.conversation_id = c.id
                GROUP BY c.id
                ORDER BY c.updated_at DESC
                """
            )
            rows = cursor.fetchall()
        return [
            ConversationSummary(
                id=row["id"],
                title=row["title"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
                message_count=row["message_count"],
            )
            for row in rows
        ]

    def rename_conversation(self, conversation_id: str, title: str) -> None:
        with get_cursor() as cursor:
            cursor.execute(
                "UPDATE conversations SET title = ?, updated_at = ? WHERE id = ?",
                (title, _now(), conversation_id),
            )

    def delete_conversation(self, conversation_id: str) -> bool:
        with get_cursor() as cursor:
            cursor.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
            deleted = cursor.rowcount > 0
        if deleted:
            logger.info("Deleted conversation %s", conversation_id)
        return deleted

    def touch_conversation(self, conversation_id: str) -> None:
        with get_cursor() as cursor:
            cursor.execute(
                "UPDATE conversations SET updated_at = ? WHERE id = ?",
                (_now(), conversation_id),
            )

    # -- Messages --------------------------------------------------------------
    def add_message(self, conversation_id: str, role: MessageRole, content: str) -> Message:
        timestamp = _now()
        with get_cursor() as cursor:
            cursor.execute(
                "INSERT INTO messages (conversation_id, role, content, created_at) "
                "VALUES (?, ?, ?, ?)",
                (conversation_id, role.value, content, timestamp),
            )
            message_id = cursor.lastrowid
        self.touch_conversation(conversation_id)
        return Message(
            id=message_id,
            conversation_id=conversation_id,
            role=role,
            content=content,
            created_at=timestamp,
        )

    def get_recent_messages(self, conversation_id: str, limit: int) -> list[Message]:
        with get_cursor() as cursor:
            cursor.execute(
                "SELECT * FROM messages WHERE conversation_id = ? "
                "ORDER BY id DESC LIMIT ?",
                (conversation_id, limit),
            )
            rows = cursor.fetchall()
        return [_row_to_message(row) for row in reversed(rows)]


conversation_repository = ConversationRepository()
