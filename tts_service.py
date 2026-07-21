"""
tts_service.py
================
Text-to-speech (TTS) service.

Synthesizes spoken audio from text via OpenAI's audio speech endpoint and
streams the resulting MP3 bytes straight back to the client — nothing is
persisted to disk, so the repository never accumulates generated audio files.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

from openai import APIError, AsyncOpenAI

from config import settings
from logger import get_logger

logger = get_logger("tts_service")

VALID_VOICES = {
    "alloy",
    "echo",
    "fable",
    "onyx",
    "nova",
    "shimmer",
    "coral",
    "verse",
}


class TextToSpeechError(RuntimeError):
    """Raised when speech synthesis fails or input is invalid."""


class TextToSpeechService:
    """Wraps `client.audio.speech` to synthesize spoken audio from text."""

    def __init__(self) -> None:
        self._client: AsyncOpenAI | None = None

    @property
    def client(self) -> AsyncOpenAI:
        if not settings.has_valid_api_key:
            raise TextToSpeechError(
                "OPENAI_API_KEY is missing or invalid. Add a valid key to your .env file."
            )
        if self._client is None:
            self._client = AsyncOpenAI(
                api_key=settings.openai_api_key,
                timeout=settings.openai_request_timeout,
            )
        return self._client

    async def synthesize_stream(
        self, text: str, voice: str | None = None
    ) -> AsyncIterator[bytes]:
        """Stream synthesized speech audio (MP3) for the given text."""
        if not text.strip():
            raise TextToSpeechError("No text supplied for speech synthesis.")

        selected_voice = voice or settings.openai_tts_voice
        if selected_voice not in VALID_VOICES:
            raise TextToSpeechError(
                f"Unknown voice '{selected_voice}'. Valid options: {sorted(VALID_VOICES)}"
            )

        try:
            async with self.client.audio.speech.with_streaming_response.create(
                model=settings.openai_tts_model,
                voice=selected_voice,
                input=text,
                response_format="mp3",
            ) as response:
                async for chunk in response.iter_bytes():
                    yield chunk
        except APIError as exc:
            logger.exception("OpenAI API error during speech synthesis")
            raise TextToSpeechError(f"Speech synthesis failed: {exc}") from exc


tts_service = TextToSpeechService()
