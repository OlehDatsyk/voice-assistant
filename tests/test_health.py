"""Tests for endpoints that work without a configured OpenAI API key."""

from __future__ import annotations


def test_health_endpoint_reports_status(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] in {"ok", "degraded"}
    assert "openai_configured" in body


def test_home_page_renders(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]


def test_list_conversations_starts_empty(client):
    response = client.get("/api/conversations")
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_settings_returns_defaults(client):
    response = client.get("/api/settings")
    assert response.status_code == 200
    body = response.json()
    assert "current" in body
    assert "available_voices" in body
    assert "alloy" in body["available_voices"]


def test_update_settings_rejects_unknown_voice(client):
    response = client.post("/api/settings", json={"voice": "not-a-real-voice"})
    assert response.status_code == 400


def test_conversation_not_found(client):
    response = client.get("/api/conversations/does-not-exist")
    assert response.status_code == 404
