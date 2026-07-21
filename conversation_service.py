"""
conversation_service.py
========================
Application layer: orchestrates conversation memory + AI replies.

This is where "business logic" lives — it knows about conversations and
messages (via the repository) and about generating replies (via the AI
service), but neither the repository nor the AI service know about each
other. FastAPI routes stay thin and only call into this service.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

from fastapi.concurrency import run_in_threadpool

from ai_service import ai_service
from config import settings
from logger import get_logger
from repository import conversation_repository
from runtime_state import runtime_state
from schemas import Conversation, ConversationSummary, MessageRole

logger = get_logger("conversation_service")


class ConversationService:
    """Coordinates conversation persistence and AI-generated replies."""

    def __init__(self) -> None:
        self._repo = conversation_repository

    async def list_conversations(self) -> list[ConversationSummary]:
        return await run_in_threadpool(self._repo.list_conversations)

    async def get_conversation(self, conversation_id: str) -> Conversation | None:
        return await run_in_threadpool(self._repo.get_conversation, conversation_id)

    async def delete_conversation(self, conversation_id: str) -> bool:
        return await run_in_threadpool(self._repo.delete_conversation, conversation_id)

    async def _get_or_create(self, conversation_id: str | None) -> Conversation:
        if conversation_id:
            existing = await run_in_threadpool(self._repo.get_conversation, conversation_id)
            if existing is not None:
                return existing
        return await run_in_threadpool(self._repo.create_conversation)

    async def _maybe_autotitle(self, conversation: Conversation, first_message: str) -> None:
        """Give a brand-new conversation a readable title from the first message."""
        if conversation.title != "New Conversation":
            return
        title = first_message.strip().splitlines()[0][:60]
        if title:
            await run_in_threadpool(
                self._repo.rename_conversation, conversation.id, title
            )

    async def stream_chat(
        self, message: str, conversation_id: str | None
    ) -> AsyncIterator[tuple[str, str]]:
        """
        Handle one turn of conversation end-to-end.

        Yields `(event_type, payload)` tuples:
          - ("conversation", conversation_id)  — once, first
          - ("delta", text_chunk)              — many times
          - ("done", full_reply_text)          — once, last
        Persists both the user message and the final assistant reply.
        """
        conversation = await self._get_or_create(conversation_id)
        yield "conversation", conversation.id

        await run_in_threadpool(
            self._repo.add_message, conversation.id, MessageRole.USER, message
        )
        await self._maybe_autotitle(conversation, message)

        history = await run_in_threadpool(
            self._repo.get_recent_messages, conversation.id, settings.max_history_messages
        )

        reply_chunks: list[str] = []
        try:
            async for delta in ai_service.stream_reply(
                history, system_prompt=runtime_state.system_prompt
            ):
                reply_chunks.append(delta)
                yield "delta", delta
        finally:
            full_reply = "".join(reply_chunks).strip()
            if full_reply:
                await run_in_threadpool(
                    self._repo.add_message,
                    conversation.id,
                    MessageRole.ASSISTANT,
                    full_reply,
                )

        yield "done", "".join(reply_chunks)


conversation_service = ConversationService()
