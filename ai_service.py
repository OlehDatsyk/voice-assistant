"""
ai_service.py
=============
Wraps the OpenAI Responses API for two capabilities:

1. `stream_reply`   — natural-language, streamed conversational replies.
2. `classify_intent` — structured-output intent classification (demonstrates
                        the Responses API's schema-constrained JSON output).

This is the only module that imports the `openai` package directly. Every other
layer talks to the AI through this service, which keeps the AI provider an
implementation detail that could be swapped later.
"""

from __future__ import annotations

from collections.abc import AsyncIterator

from openai import APIError, AsyncOpenAI

from config import settings
from logger import get_logger
from schemas import Message, VoiceIntent

logger = get_logger("ai_service")


class AIServiceError(RuntimeError):
    """Raised when the AI provider fails or is misconfigured."""


class AIService:
    """Thin, testable wrapper around the OpenAI Responses API."""

    def __init__(self) -> None:
        self._client: AsyncOpenAI | None = None

    @property
    def client(self) -> AsyncOpenAI:
        if not settings.has_valid_api_key:
            raise AIServiceError(
                "OPENAI_API_KEY is missing or invalid. Add a valid key to your .env file."
            )
        if self._client is None:
            self._client = AsyncOpenAI(
                api_key=settings.openai_api_key,
                timeout=settings.openai_request_timeout,
            )
        return self._client

    @staticmethod
    def _to_responses_input(
        history: list[Message], system_prompt: str
    ) -> list[dict[str, str]]:
        """Convert stored messages into the Responses API `input` format."""
        items: list[dict[str, str]] = [{"role": "system", "content": system_prompt}]
        for message in history:
            items.append({"role": message.role.value, "content": message.content})
        return items

    async def stream_reply(
        self,
        history: list[Message],
        system_prompt: str | None = None,
        model: str | None = None,
    ) -> AsyncIterator[str]:
        """
        Stream the assistant's reply as text chunks.

        Yields incremental text deltas as they arrive from the Responses API so
        the caller can forward them to the client (and to the TTS pipeline)
        with minimal latency.
        """
        prompt = system_prompt or settings.system_prompt
        model_name = model or settings.openai_chat_model
        input_items = self._to_responses_input(history, prompt)

        try:
            async with self.client.responses.stream(
                model=model_name,
                input=input_items,
            ) as stream:
                async for event in stream:
                    if event.type == "response.output_text.delta":
                        yield event.delta
                    elif event.type == "response.error":
                        logger.error("Responses API stream error: %s", event.error)
                        raise AIServiceError(str(event.error))
                # Ensure the stream is fully consumed/finalized.
                await stream.get_final_response()
        except APIError as exc:
            logger.exception("OpenAI API error during streaming")
            raise AIServiceError(f"OpenAI API error: {exc}") from exc

    async def complete_reply(
        self,
        history: list[Message],
        system_prompt: str | None = None,
        model: str | None = None,
    ) -> str:
        """Non-streaming convenience wrapper — returns the full reply as one string."""
        chunks: list[str] = []
        async for chunk in self.stream_reply(history, system_prompt, model):
            chunks.append(chunk)
        return "".join(chunks)

    async def classify_intent(self, text: str) -> VoiceIntent:
        """
        Classify a spoken command into a structured `VoiceIntent` using the
        Responses API's structured-output (schema-constrained JSON) feature.
        """
        try:
            response = await self.client.responses.parse(
                model=settings.openai_chat_model,
                input=[
                    {
                        "role": "system",
                        "content": (
                            "Classify the user's voice command. Respond only with "
                            "the requested structured fields."
                        ),
                    },
                    {"role": "user", "content": text},
                ],
                text_format=VoiceIntent,
            )
        except APIError as exc:
            logger.exception("OpenAI API error during intent classification")
            raise AIServiceError(f"OpenAI API error: {exc}") from exc

        parsed = response.output_parsed
        if parsed is None:
            raise AIServiceError("Model did not return a parsable structured response.")
        return parsed


ai_service = AIService()
