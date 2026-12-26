"""
main.py
=======
FastAPI application entrypoint (presentation layer).

Wires together the API routes with the application/service layer. Routes stay
thin: they validate input (via Pydantic schemas), delegate to a service, and
shape the HTTP response. No business logic lives here.

Run with:
    uvicorn main:app --reload
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from ai_service import AIServiceError, ai_service
from config import settings
from conversation_service import conversation_service
from logger import get_logger
from runtime_state import runtime_state
from schemas import (
    ChatRequest,
    Conversation,
    ConversationSummary,
    HealthStatus,
    SettingsPayload,
    SettingsUpdateRequest,
    SpeechRequest,
    TranscriptionResponse,
    VoiceIntent,
)
from stt_service import SpeechToTextError, stt_service
from tts_service import VALID_VOICES, TextToSpeechError, tts_service

logger = get_logger("main")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    from database import init_db

    init_db()
    if not settings.has_valid_api_key:
        logger.warning(
            "OPENAI_API_KEY is not set (or invalid). Voice/chat features will "
            "return errors until it is configured in .env."
        )
    logger.info("%s starting on %s:%s", settings.app_name, settings.app_host, settings.app_port)
    yield
    logger.info("%s shutting down", settings.app_name)


app = FastAPI(
    title=settings.app_name,
    description="A production-ready voice AI assistant powered by the OpenAI Responses API.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# --------------------------------------------------------------------------- #
# Frontend
# --------------------------------------------------------------------------- #
@app.get("/", response_class=HTMLResponse, tags=["frontend"])
async def index(request: Request) -> HTMLResponse:
    return templates.TemplateResponse(request, "index.html", {"app_name": settings.app_name})


# --------------------------------------------------------------------------- #
# Health
# --------------------------------------------------------------------------- #
@app.get("/api/health", response_model=HealthStatus, tags=["system"])
async def health() -> HealthStatus:
    return HealthStatus(
        status="ok" if settings.has_valid_api_key else "degraded",
        openai_configured=settings.has_valid_api_key,
        app_name=settings.app_name,
        app_env=settings.app_env,
    )


# --------------------------------------------------------------------------- #
# Conversations / history
# --------------------------------------------------------------------------- #
@app.get("/api/conversations", response_model=list[ConversationSummary], tags=["conversations"])
async def list_conversations() -> list[ConversationSummary]:
    return await conversation_service.list_conversations()


@app.get(
    "/api/conversations/{conversation_id}",
    response_model=Conversation,
    tags=["conversations"],
)
async def get_conversation(conversation_id: str) -> Conversation:
    conversation = await conversation_service.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Conversation not found")
    return conversation


@app.delete(
    "/api/conversations/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_model=None,
    tags=["conversations"],
)
async def delete_conversation(conversation_id: str) -> None:
    deleted = await conversation_service.delete_conversation(conversation_id)
    if not deleted:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Conversation not found")


@app.get("/api/conversations/{conversation_id}/export", tags=["conversations"])
async def export_conversation(conversation_id: str) -> StreamingResponse:
    conversation = await conversation_service.get_conversation(conversation_id)
    if conversation is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Conversation not found")

    lines = [f"# {conversation.title}", ""]
    for message in conversation.messages:
        speaker = "You" if message.role.value == "user" else "Assistant"
        lines.append(f"**{speaker}** ({message.created_at}):\n{message.content}\n")
    markdown = "\n".join(lines)

    def _iter() -> AsyncIterator[bytes]:
        yield markdown.encode("utf-8")

    return StreamingResponse(
        _iter(),
        media_type="text/markdown",
        headers={
            "Content-Disposition": f'attachment; filename="{conversation.id}.md"'
        },
    )


# --------------------------------------------------------------------------- #
# Chat (streaming, Server-Sent Events)
# --------------------------------------------------------------------------- #
def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


@app.post("/api/chat/stream", tags=["chat"])
async def chat_stream(payload: ChatRequest) -> StreamingResponse:
    async def event_generator() -> AsyncIterator[str]:
        try:
            async for event_type, content in conversation_service.stream_chat(
                payload.message, payload.conversation_id
            ):
                if event_type == "conversation":
                    yield _sse("conversation", {"conversation_id": content})
                elif event_type == "delta":
                    yield _sse("delta", {"text": content})
                elif event_type == "done":
                    yield _sse("done", {"text": content})
        except AIServiceError as exc:
            logger.error("AI service error: %s", exc)
            yield _sse("error", {"message": str(exc)})

    return StreamingResponse(event_generator(), media_type="text/event-stream")


@app.post("/api/chat/intent", response_model=VoiceIntent, tags=["chat"])
async def classify_intent(payload: ChatRequest) -> VoiceIntent:
    try:
        return await ai_service.classify_intent(payload.message)
    except AIServiceError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc


# --------------------------------------------------------------------------- #
# Speech-to-text
# --------------------------------------------------------------------------- #
@app.post("/api/transcribe", response_model=TranscriptionResponse, tags=["voice"])
async def transcribe(audio: UploadFile) -> TranscriptionResponse:
    audio_bytes = await audio.read()
    try:
        text = await stt_service.transcribe(
            audio_bytes, filename=audio.filename or "recording.webm"
        )
    except SpeechToTextError as exc:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc)) from exc
    return TranscriptionResponse(text=text, model=settings.openai_transcription_model)


# --------------------------------------------------------------------------- #
# Text-to-speech
# --------------------------------------------------------------------------- #
@app.post("/api/speak", tags=["voice"])
async def speak(payload: SpeechRequest) -> StreamingResponse:
    voice = payload.voice or runtime_state.voice
    if not payload.text.strip():
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY, "No text supplied for speech synthesis."
        )
    if voice not in VALID_VOICES:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, f"Unknown voice '{voice}'.")

    # Pull the first chunk before the response starts: a missing or rejected
    # key, or an OpenAI outage, fails here, while a 502 with a `detail` can
    # still be sent (the frontend shows it). Once audio is flowing, the
    # status line is gone and a later error can only end the stream.
    chunks = tts_service.synthesize_stream(payload.text, voice)
    try:
        first_chunk = await anext(chunks)
    except StopAsyncIteration:
        first_chunk = b""
    except TextToSpeechError as exc:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, str(exc)) from exc

    async def audio_stream() -> AsyncIterator[bytes]:
        try:
            yield first_chunk
            async for chunk in chunks:
                yield chunk
        except TextToSpeechError as exc:
            logger.error("TTS streaming error: %s", exc)
        finally:
            await chunks.aclose()

    return StreamingResponse(audio_stream(), media_type="audio/mpeg")


# --------------------------------------------------------------------------- #
# Settings
# --------------------------------------------------------------------------- #
@app.get("/api/settings", tags=["settings"])
async def get_runtime_settings() -> dict:
    return {
        "current": SettingsPayload(
            voice=runtime_state.voice,
            chat_model=settings.openai_chat_model,
            system_prompt=runtime_state.system_prompt,
        ),
        "available_voices": sorted(VALID_VOICES),
    }


@app.post("/api/settings", response_model=SettingsPayload, tags=["settings"])
async def update_runtime_settings(payload: SettingsUpdateRequest) -> SettingsPayload:
    if payload.voice is not None:
        if payload.voice not in VALID_VOICES:
            raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Unknown voice '{payload.voice}'")
        runtime_state.voice = payload.voice
    if payload.system_prompt is not None and payload.system_prompt.strip():
        runtime_state.system_prompt = payload.system_prompt.strip()

    return SettingsPayload(
        voice=runtime_state.voice,
        chat_model=settings.openai_chat_model,
        system_prompt=runtime_state.system_prompt,
    )
