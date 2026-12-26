"""/api/speak through the real OpenAI SDK, with HTTP served by a mock transport."""

from __future__ import annotations

import httpx
import pytest
from openai import AsyncOpenAI

from config import settings
from tts_service import tts_service


@pytest.fixture()
def openai_reply(monkeypatch):
    """Route tts_service's SDK client to a handler; returns the request log."""
    requests: list[httpx.Request] = []

    def install(handler):
        def record(request: httpx.Request) -> httpx.Response:
            requests.append(request)
            return handler(request)

        monkeypatch.setattr(settings, "openai_api_key", "sk-test")
        client = AsyncOpenAI(
            api_key="sk-test",
            http_client=httpx.AsyncClient(transport=httpx.MockTransport(record)),
            max_retries=0,
        )
        monkeypatch.setattr(tts_service, "_client", client)
        return requests

    return install


def test_speak_streams_audio(client, openai_reply):
    audio = b"ID3" + b"\x00" * 5000
    requests = openai_reply(
        lambda request: httpx.Response(200, content=audio, headers={"content-type": "audio/mpeg"})
    )

    response = client.post("/api/speak", json={"text": "Hello", "voice": "nova"})

    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/mpeg"
    assert response.content == audio
    assert requests[0].url.path == "/v1/audio/speech"


def test_speak_reports_rejected_key(client, openai_reply):
    openai_reply(
        lambda request: httpx.Response(
            401,
            json={"error": {"message": "Incorrect API key", "type": "invalid_request_error"}},
        )
    )

    response = client.post("/api/speak", json={"text": "Hello"})

    assert response.status_code == 502
    assert "Speech synthesis failed" in response.json()["detail"]


def test_speak_reports_missing_key(client, monkeypatch):
    monkeypatch.setattr(settings, "openai_api_key", "")

    response = client.post("/api/speak", json={"text": "Hello"})

    assert response.status_code == 502
    assert "OPENAI_API_KEY" in response.json()["detail"]
