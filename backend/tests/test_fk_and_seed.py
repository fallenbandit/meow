"""Regression tests for FK validation, seed idempotency, and parent creation."""

import pytest

# Parent-facing routes are gated by the demo token (see `backend.auth.demo`).
# Use the canonical demo token so we test real FK behaviour past the gate.
_PARENT_AUTH = {"Authorization": "Bearer demo-parent-001"}


@pytest.mark.asyncio
async def test_seed_is_idempotent(client) -> None:
    """Calling /seed twice must return the same IDs (no duplicate rows)."""
    first = await client.post("/api/v1/seed")
    assert first.status_code == 200, first.text
    first_body = first.json()

    second = await client.post("/api/v1/seed")
    assert second.status_code == 200, second.text
    second_body = second.json()

    assert first_body["parent_id"] == second_body["parent_id"]
    assert first_body["child_id"] == second_body["child_id"]
    assert first_body["assignment_id"] == second_body["assignment_id"]
    assert second_body["message"] == "Demo data already exists"


@pytest.mark.asyncio
async def test_create_session_with_bogus_child_returns_404(client) -> None:
    response = await client.post(
        "/api/v1/sessions",
        json={"child_id": "does-not-exist", "assignment_id": "also-bogus"},
        headers=_PARENT_AUTH,
    )
    assert response.status_code == 404, response.text


@pytest.mark.asyncio
async def test_create_session_with_bogus_assignment_returns_404(client) -> None:
    # Seed first so we have a real child, then pair it with a bogus assignment.
    seed = (await client.post("/api/v1/seed")).json()
    response = await client.post(
        "/api/v1/sessions",
        json={"child_id": seed["child_id"], "assignment_id": "no-such-assignment"},
        headers=_PARENT_AUTH,
    )
    assert response.status_code == 404, response.text
    assert "assignment" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_ingest_events_with_bogus_session_returns_404(client) -> None:
    response = await client.post(
        "/api/v1/events",
        json=[
            {
                "session_id": "nope",
                "event_type": "drift_detected",
            }
        ],
    )
    assert response.status_code == 404, response.text


@pytest.mark.asyncio
async def test_create_parent_returns_empty_children_list(client) -> None:
    """POST /parents must serialize without triggering a lazy-load (C17)."""
    response = await client.post(
        "/api/v1/parents",
        json={"name": "Ada Lovelace", "email": "ada@example.com"},
    )
    assert response.status_code == 201, response.text
    body = response.json()
    assert body["children"] == []
    assert body["name"] == "Ada Lovelace"
    assert body["email"] == "ada@example.com"
