"""
logger.py
=========
Centralized logging configuration for the whole application.

Provides `get_logger(name)` which returns a module-scoped logger writing to both
the console (human-readable) and a rotating log file (for diagnostics), configured
once from `config.settings`.
"""

from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler

from config import settings

_CONFIGURED = False

_LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
_DATE_FORMAT = "%Y-%m-%d %H:%M:%S"


def _configure_root_logger() -> None:
    global _CONFIGURED
    if _CONFIGURED:
        return

    root = logging.getLogger("voice_assistant")
    root.setLevel(settings.log_level.upper())
    root.propagate = False

    formatter = logging.Formatter(_LOG_FORMAT, datefmt=_DATE_FORMAT)

    console_handler = logging.StreamHandler(stream=sys.stdout)
    console_handler.setFormatter(formatter)
    root.addHandler(console_handler)

    try:
        file_handler = RotatingFileHandler(
            settings.log_full_path,
            maxBytes=2_000_000,  # 2 MB per file, keeps the repo/runtime lightweight
            backupCount=3,
            encoding="utf-8",
        )
        file_handler.setFormatter(formatter)
        root.addHandler(file_handler)
    except OSError:
        # If the filesystem is read-only or the path is unavailable, fall back to
        # console-only logging rather than crashing the application.
        root.warning("Could not attach file log handler; logging to console only.")

    _CONFIGURED = True


def get_logger(name: str) -> logging.Logger:
    """Return a logger namespaced under `voice_assistant.<name>`."""
    _configure_root_logger()
    return logging.getLogger(f"voice_assistant.{name}")
