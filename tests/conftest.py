"""Shared pytest fixtures for the test suite."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

# Ensure the repository root is importable when tests are run from any cwd.
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

# Use an isolated, disposable database file for the test run.
os.environ.setdefault("DATABASE_PATH", "test_voice_assistant.db")
os.environ.setdefault("OPENAI_API_KEY", "")


@pytest.fixture(scope="session", autouse=True)
def _cleanup_test_db():
    yield
    test_db = ROOT_DIR / "test_voice_assistant.db"
    if test_db.exists():
        test_db.unlink()


@pytest.fixture()
def client():
    from fastapi.testclient import TestClient

    from main import app

    with TestClient(app) as test_client:
        yield test_client
