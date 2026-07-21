"""Unit tests for `repository.ConversationRepository` against a real SQLite file."""

from __future__ import annotations

from database import init_db
from repository import ConversationRepository
from schemas import MessageRole


def test_create_and_fetch_conversation():
    init_db()
    repo = ConversationRepository()

    conversation = repo.create_conversation()
    fetched = repo.get_conversation(conversation.id)

    assert fetched is not None
    assert fetched.id == conversation.id
    assert fetched.messages == []


def test_add_message_and_recent_history():
    init_db()
    repo = ConversationRepository()
    conversation = repo.create_conversation()

    repo.add_message(conversation.id, MessageRole.USER, "Hello there")
    repo.add_message(conversation.id, MessageRole.ASSISTANT, "Hi! How can I help?")

    history = repo.get_recent_messages(conversation.id, limit=10)
    assert len(history) == 2
    assert history[0].role == MessageRole.USER
    assert history[1].role == MessageRole.ASSISTANT


def test_delete_conversation():
    init_db()
    repo = ConversationRepository()
    conversation = repo.create_conversation()

    assert repo.delete_conversation(conversation.id) is True
    assert repo.get_conversation(conversation.id) is None
    assert repo.delete_conversation(conversation.id) is False
