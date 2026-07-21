"""
schemas.py
==========
Pydantic v2 models shared across the application.

These double as the "domain layer" of the Clean Architecture split: plain,
framework-agnostic data contracts that the services, repository, and API layer
all speak, so each layer can be tested and swapped independently.
"""

from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


# --------------------------------------------------------------------------- #
# Domain models
# --------------------------------------------------------------------------- #
class MessageRole(StrEnum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"


class Message(BaseModel):
    """A single message stored in a conversation."""

    model_config = ConfigDict(from_attributes=True)

    id: int | None = None
    conversation_id: str
    role: MessageRole
    content: str
    created_at: datetime


class Conversation(BaseModel):
    """A conversation thread, optionally including its full message history."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    created_at: datetime
    updated_at: datetime
    messages: list[Message] = Field(default_factory=list)


class ConversationSummary(BaseModel):
    """Lightweight representation used for history listings."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int


# --------------------------------------------------------------------------- #
# API request / response contracts
# --------------------------------------------------------------------------- #
class ChatRequest(BaseModel):
    """Body for POST /api/chat/stream."""

    message: str = Field(..., min_length=1, max_length=8000)
    conversation_id: str | None = Field(
        default=None, description="Existing conversation id, or omit to start a new one"
    )


class ChatStreamEventType(StrEnum):
    CONVERSATION = "conversation"  # emitted once, carries the conversation id
    DELTA = "delta"  # a chunk of assistant text
    DONE = "done"  # stream finished
    ERROR = "error"  # something went wrong mid-stream


class TranscriptionResponse(BaseModel):
    """Response for POST /api/transcribe."""

    text: str
    model: str


class SpeechRequest(BaseModel):
    """Body for POST /api/speak."""

    text: str = Field(..., min_length=1, max_length=4000)
    voice: str | None = Field(default=None, description="Overrides the default TTS voice")


class VoiceIntent(BaseModel):
    """
    Structured-output schema used to classify a spoken command.

    Demonstrates the OpenAI Responses API's structured-output capability: the
    model is constrained to return JSON matching this exact schema.
    """

    intent: Literal[
        "general_question",
        "set_reminder",
        "play_media",
        "device_control",
        "small_talk",
        "unknown",
    ]
    summary: str = Field(..., description="One-sentence paraphrase of what the user wants")
    confidence: float = Field(..., ge=0.0, le=1.0)


class SettingsPayload(BaseModel):
    """Runtime, user-adjustable settings (subset of `config.Settings`)."""

    voice: str
    chat_model: str
    system_prompt: str


class SettingsUpdateRequest(BaseModel):
    voice: str | None = None
    system_prompt: str | None = Field(default=None, max_length=2000)


class HealthStatus(BaseModel):
    status: Literal["ok", "degraded"]
    openai_configured: bool
    app_name: str
    app_env: str
