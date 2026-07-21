"""
config.py
=========
Centralized application configuration.

All runtime configuration is loaded from environment variables (optionally via a
`.env` file) using Pydantic v2's `pydantic-settings`. This is the single source of
truth for configuration values used across the application layers (services,
repository, API routes).

No other module should call `os.getenv` directly — everything should flow through
the `Settings` object exposed here as `settings`.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    """Strongly-typed application settings, populated from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Application metadata -------------------------------------------------
    app_name: str = "Voice Assistant"
    app_env: str = Field(default="development", description="development | production")
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    debug: bool = True

    # --- OpenAI ----------------------------------------------------------------
    openai_api_key: str = Field(default="", description="Your OpenAI API key")
    openai_chat_model: str = Field(
        default="gpt-4o-mini",
        description="Model used with the OpenAI Responses API for conversation",
    )
    openai_transcription_model: str = Field(
        default="gpt-4o-mini-transcribe",
        description="Model used for speech-to-text transcription",
    )
    openai_tts_model: str = Field(
        default="gpt-4o-mini-tts",
        description="Model used for text-to-speech synthesis",
    )
    openai_tts_voice: str = Field(
        default="alloy",
        description="Default TTS voice (alloy, echo, fable, onyx, nova, shimmer, coral, verse)",
    )
    openai_request_timeout: float = 60.0

    # --- Conversation behaviour --------------------------------------------
    system_prompt: str = (
        "You are Nova, a helpful, concise voice assistant. "
        "The user is speaking to you, so keep replies short, natural, and "
        "conversational — suitable for being read aloud. Avoid long lists or "
        "markdown formatting unless the user explicitly asks for written detail."
    )
    max_history_messages: int = Field(
        default=20, description="Number of past messages kept as conversation memory"
    )

    # --- Storage -----------------------------------------------------------
    database_path: str = Field(default="voice_assistant.db")

    # --- Networking / CORS ---------------------------------------------------
    cors_allow_origins: str = Field(
        default="*", description="Comma-separated list of allowed origins, or *"
    )

    # --- Logging -------------------------------------------------------------
    log_level: str = "INFO"
    log_file: str = "voice_assistant.log"

    @field_validator("openai_api_key")
    @classmethod
    def _strip_key(cls, value: str) -> str:
        return value.strip()

    @property
    def database_full_path(self) -> Path:
        path = Path(self.database_path)
        if not path.is_absolute():
            path = BASE_DIR / path
        return path

    @property
    def log_full_path(self) -> Path:
        path = Path(self.log_file)
        if not path.is_absolute():
            path = BASE_DIR / path
        return path

    @property
    def cors_origins_list(self) -> list[str]:
        if self.cors_allow_origins.strip() == "*":
            return ["*"]
        return [origin.strip() for origin in self.cors_allow_origins.split(",") if origin.strip()]

    @property
    def has_valid_api_key(self) -> bool:
        return bool(self.openai_api_key) and self.openai_api_key.startswith("sk-")


@lru_cache
def get_settings() -> Settings:
    """Return a cached, process-wide `Settings` instance."""
    return Settings()


settings = get_settings()
