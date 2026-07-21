"""
stt_service.py
===============
Speech-to-text (STT) service.

Sends recorded audio (captured in the browser via the MediaRecorder API) to
OpenAI's audio transcription endpoint and returns plain text. No audio is ever
written to disk — everything is handled in memory, which keeps the repository
and runtime footprint small and avoids leaking recordings.
"""

from __future__ import annotations

from openai import APIError, AsyncOpenAI

from config import settings
from logger import get_logger

logger = get_logger("stt_service")

_MAX_AUDIO_BYTES = 25 * 1024 * 1024  # OpenAI's own limit for audio uploads


class SpeechToTextError(RuntimeError):
    """Raised when transcription fails or input is invalid."""


class SpeechToTextService:
    """Wraps `client.audio.transcriptions` for microphone-captured audio."""

    def __init__(self) -> None:
        self._client: AsyncOpenAI | None = None

    @property
    def client(self) -> AsyncOpenAI:
        if not settings.has_valid_api_key:
            raise SpeechToTextError(
                "OPENAI_API_KEY is missing or invalid. Add a valid key to your .env file."
            )
        if self._client is None:
            self._client = AsyncOpenAI(
                api_key=settings.openai_api_key,
                timeout=settings.openai_request_timeout,
            )
        return self._client

    async def transcribe(
        self, audio_bytes: bytes, filename: str = "recording.webm"
    ) -> str:
        """Transcribe raw audio bytes into text."""
        if not audio_bytes:
            raise SpeechToTextError("No audio data received.")
        if len(audio_bytes) > _MAX_AUDIO_BYTES:
            raise SpeechToTextError("Audio file is too large (max 25 MB).")

        try:
            transcription = await self.client.audio.transcriptions.create(
                model=settings.openai_transcription_model,
                file=(filename, audio_bytes),
            )
        except APIError as exc:
            logger.exception("OpenAI API error during transcription")
            raise SpeechToTextError(f"Transcription failed: {exc}") from exc

        text = (transcription.text or "").strip()
        logger.info("Transcribed %d bytes -> %d chars", len(audio_bytes), len(text))
        return text


stt_service = SpeechToTextService()
