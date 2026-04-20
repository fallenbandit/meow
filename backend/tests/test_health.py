"""Tests for the top-level /health endpoint used by demo smoke checks."""

from __future__ import annotations

import pytest

from backend.services import pings


@pytest.mark.asyncio
async def test_health_returns_expected_shape(client, monkeypatch) -> None:
    """/health must return exactly the keys consumed by sibling demo tooling."""

    async def fake_claude() -> tuple[bool, int]:
        return True, 380

    monkeypatch.setattr(pings, "ping_claude_cheap", fake_claude)

    response = await client.get("/health")
    assert response.status_code == 200, response.text

    body = response.json()
    assert set(body.keys()) == {
        "db",
        "claude",
        "classifier_latency_ms",
        "ws_ready",
        "demo_mode",
    }

    # Types are part of the contract — parent PWA reads them without parsing.
    assert isinstance(body["db"], bool)
    assert isinstance(body["claude"], bool)
    assert isinstance(body["classifier_latency_ms"], int)
    assert isinstance(body["ws_ready"], bool)
    assert isinstance(body["demo_mode"], bool)


@pytest.mark.asyncio
async def test_health_reports_db_ok_against_fresh_session(client, monkeypatch) -> None:
    async def fake_claude() -> tuple[bool, int]:
        return False, 0

    monkeypatch.setattr(pings, "ping_claude_cheap", fake_claude)

    response = await client.get("/health")
    body = response.json()
    assert body["db"] is True
    # claude was forced to fail — endpoint must still return 200 and report it.
    assert body["claude"] is False
    assert body["classifier_latency_ms"] == 0


@pytest.mark.asyncio
async def test_health_is_not_behind_auth(client, monkeypatch) -> None:
    """Sibling tooling curls /health with no token — it must stay public."""

    async def fake_claude() -> tuple[bool, int]:
        return True, 42

    monkeypatch.setattr(pings, "ping_claude_cheap", fake_claude)

    # No Authorization header set.
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.json()["claude"] is True


@pytest.mark.asyncio
async def test_health_path_is_top_level_not_versioned(client, monkeypatch) -> None:
    """Contract: path is /health, not /api/v1/health."""

    async def fake_claude() -> tuple[bool, int]:
        return True, 10

    monkeypatch.setattr(pings, "ping_claude_cheap", fake_claude)

    versioned = await client.get("/api/v1/health")
    assert versioned.status_code == 404

    top = await client.get("/health")
    assert top.status_code == 200


@pytest.mark.asyncio
async def test_ping_db_returns_true_on_success() -> None:
    from backend.database import async_session_factory

    async with async_session_factory() as session:
        assert await pings.ping_db(session) is True


@pytest.mark.asyncio
async def test_ping_claude_cheap_caches_for_30s(monkeypatch) -> None:
    """Successive calls within a 30s bucket must not re-invoke the API."""

    calls = {"n": 0}

    async def fake_invoke() -> tuple[bool, int]:
        calls["n"] += 1
        return True, 123

    # Reset cache and swap out the actual-network function.
    pings._claude_cache.clear()
    monkeypatch.setattr(pings, "_invoke_claude_cheap", fake_invoke)
    monkeypatch.setattr(pings, "_time_bucket", lambda: 1)

    first = await pings.ping_claude_cheap()
    second = await pings.ping_claude_cheap()
    assert first == (True, 123)
    assert second == (True, 123)
    assert calls["n"] == 1

    # New bucket -> new call.
    monkeypatch.setattr(pings, "_time_bucket", lambda: 2)
    third = await pings.ping_claude_cheap()
    assert third == (True, 123)
    assert calls["n"] == 2
