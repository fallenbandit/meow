"""Tests for the demo-mode parent bearer-token gate.

These exercise `backend.auth.demo.require_parent` through the real HTTP app
so we verify the dependency is actually wired into the parent routers.
"""

import pytest

from backend.config import settings


PARENT_TOKEN = "demo-parent-001"


@pytest.mark.asyncio
async def test_approvals_requires_bearer_token(client) -> None:
    response = await client.get("/api/v1/approvals")
    assert response.status_code == 401, response.text
    assert response.json()["detail"] == "Invalid token"


@pytest.mark.asyncio
async def test_approvals_accepts_valid_token(client) -> None:
    response = await client.get(
        "/api/v1/approvals",
        headers={"Authorization": f"Bearer {PARENT_TOKEN}"},
    )
    assert response.status_code == 200, response.text
    assert response.json() == []


@pytest.mark.asyncio
async def test_approvals_rejects_wrong_token(client) -> None:
    response = await client.get(
        "/api/v1/approvals",
        headers={"Authorization": "Bearer nope"},
    )
    assert response.status_code == 401, response.text


@pytest.mark.asyncio
async def test_sessions_list_requires_bearer_token(client) -> None:
    response = await client.get("/api/v1/sessions")
    assert response.status_code == 401, response.text


@pytest.mark.asyncio
async def test_sessions_list_accepts_valid_token(client) -> None:
    response = await client.get(
        "/api/v1/sessions",
        headers={"Authorization": f"Bearer {PARENT_TOKEN}"},
    )
    assert response.status_code == 200, response.text


@pytest.mark.asyncio
async def test_summary_requires_bearer_token(client) -> None:
    response = await client.get("/api/v1/sessions/does-not-exist/summary")
    assert response.status_code == 401, response.text


@pytest.mark.asyncio
async def test_summary_accepts_valid_token_and_falls_through_to_404(client) -> None:
    # Valid token should clear auth and surface the underlying 404 instead.
    response = await client.get(
        "/api/v1/sessions/does-not-exist/summary",
        headers={"Authorization": f"Bearer {PARENT_TOKEN}"},
    )
    assert response.status_code == 404, response.text


@pytest.mark.asyncio
async def test_student_events_endpoint_is_not_gated(client) -> None:
    # /events is student-facing ingestion and must stay open for the agent.
    response = await client.post("/api/v1/events", json=[])
    assert response.status_code == 201, response.text


@pytest.mark.asyncio
async def test_demo_mode_disabled_returns_501(client, monkeypatch) -> None:
    monkeypatch.setattr(settings, "demo_mode", False)
    response = await client.get(
        "/api/v1/approvals",
        headers={"Authorization": f"Bearer {PARENT_TOKEN}"},
    )
    assert response.status_code == 501, response.text
    assert "not implemented" in response.json()["detail"].lower()
