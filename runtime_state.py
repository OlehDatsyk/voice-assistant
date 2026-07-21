"""
runtime_state.py
=================
Tiny in-memory store for the handful of settings a user can change at runtime
from the Settings tab (TTS voice, system prompt) without restarting the app.

This is intentionally process-wide, mutable state — appropriate because this
is a single-user, local voice assistant rather than a multi-tenant service.
If multi-user support is ever needed, this should become per-session state.
"""

from __future__ import annotations

from dataclasses import dataclass

from config import settings


@dataclass
class RuntimeState:
    voice: str = settings.openai_tts_voice
    system_prompt: str = settings.system_prompt


runtime_state = RuntimeState()
