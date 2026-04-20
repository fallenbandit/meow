"""Regression tests for Chromebook evaluation and approval event tracking."""

import pytest

_PARENT_AUTH = {"Authorization": "Bearer demo-parent-001"}


@pytest.mark.asyncio
async def test_session_response_includes_nested_child_and_assignment(client) -> None:
    seed = (await client.post("/api/v1/seed")).json()
    created = await client.post(
        "/api/v1/sessions",
        json={
            "child_id": seed["child_id"],
            "assignment_id": seed["assignment_id"],
        },
        headers=_PARENT_AUTH,
    )
    assert created.status_code == 201, created.text
    body = created.json()

    assert body["child"]["id"] == seed["child_id"]
    assert body["child"]["name"] == "Billy"
    assert body["assignment"]["id"] == seed["assignment_id"]
    assert body["assignment"]["title"] == "Pythagorean Theorem Practice"


@pytest.mark.asyncio
async def test_chromebook_evaluate_creates_classification_events(client) -> None:
    seed = (await client.post("/api/v1/seed")).json()
    session = await client.post(
        "/api/v1/sessions",
        json={
            "child_id": seed["child_id"],
            "assignment_id": seed["assignment_id"],
        },
        headers=_PARENT_AUTH,
    )
    session_body = session.json()

    response = await client.post(
        "/api/v1/chromebook/evaluate",
        json={
            "session_id": session_body["id"],
            "window_title": "Chegg Study | Pythagorean theorem answers",
            "url": "https://www.chegg.com/homework-help/questions-and-answers",
        },
    )
    assert response.status_code == 201, response.text

    body = response.json()
    assert body["assignment"]["id"] == seed["assignment_id"]
    assert body["classification"]["state"] == "shortcut_seeking"
    assert body["intervention"]["should_intervene"] is True
    assert body["intervention"]["intervention_type"] == "explanation_redirect"
    assert body["pending_approval"] is None

    events = await client.get(f"/api/v1/sessions/{session_body['id']}/events", headers=_PARENT_AUTH)
    assert events.status_code == 200, events.text
    event_types = [event["event_type"] for event in events.json()]
    assert event_types == [
        "window_changed",
        "alignment_scored",
        "shortcut_detected",
        "intervention_rendered",
    ]


@pytest.mark.asyncio
async def test_chromebook_evaluate_falls_back_without_model_key(client) -> None:
    seed = (await client.post("/api/v1/seed")).json()
    session = await client.post(
        "/api/v1/sessions",
        json={
            "child_id": seed["child_id"],
            "assignment_id": seed["assignment_id"],
        },
        headers=_PARENT_AUTH,
    )
    session_body = session.json()

    response = await client.post(
        "/api/v1/chromebook/evaluate",
        json={
            "session_id": session_body["id"],
            "window_title": "Researching triangles on an unfamiliar blog",
            "url": "https://example.com/triangle-notes",
        },
    )
    assert response.status_code == 201, response.text

    body = response.json()
    assert body["classification"]["state"] == "plausibly_related"
    assert body["classification"]["confidence"] == 0.45
    assert body["intervention"]["should_intervene"] is False


@pytest.mark.asyncio
async def test_chromebook_evaluate_accepts_optional_screenshot_payload(client) -> None:
    seed = (await client.post("/api/v1/seed")).json()
    session = await client.post(
        "/api/v1/sessions",
        json={
            "child_id": seed["child_id"],
            "assignment_id": seed["assignment_id"],
        },
        headers=_PARENT_AUTH,
    )
    session_body = session.json()

    response = await client.post(
        "/api/v1/chromebook/evaluate",
        json={
            "session_id": session_body["id"],
            "window_title": "Chegg Study | Pythagorean theorem answers",
            "url": "https://www.chegg.com/homework-help/questions-and-answers",
            "screenshot_b64": "ZmFrZS1zY3JlZW5zaG90",
        },
    )
    assert response.status_code == 201, response.text

    body = response.json()
    assert body["classification"]["state"] == "shortcut_seeking"


@pytest.mark.asyncio
async def test_approval_events_are_logged_and_session_filter_works(client) -> None:
    seed = (await client.post("/api/v1/seed")).json()
    session = await client.post(
        "/api/v1/sessions",
        json={
            "child_id": seed["child_id"],
            "assignment_id": seed["assignment_id"],
        },
        headers=_PARENT_AUTH,
    )
    session_id = session.json()["id"]

    approval = await client.post(
        "/api/v1/approvals",
        json={
            "session_id": session_id,
            "requested_target": "https://claude.ai/",
            "child_reason": "Need help understanding a proof.",
        },
        headers=_PARENT_AUTH,
    )
    assert approval.status_code == 201, approval.text
    approval_body = approval.json()

    pending = await client.get(
        f"/api/v1/approvals?status=pending&session_id={session_id}",
        headers=_PARENT_AUTH,
    )
    assert pending.status_code == 200, pending.text
    pending_body = pending.json()
    assert len(pending_body) == 1
    assert pending_body[0]["id"] == approval_body["id"]

    resolved = await client.patch(
        f"/api/v1/approvals/{approval_body['id']}",
        json={
            "status": "approved_once",
            "parent_response": "Use it for hints only.",
        },
        headers=_PARENT_AUTH,
    )
    assert resolved.status_code == 200, resolved.text

    events = await client.get(
        f"/api/v1/sessions/{session_id}/events", headers=_PARENT_AUTH,
    )
    assert events.status_code == 200, events.text
    event_types = [event["event_type"] for event in events.json()]
    assert event_types == ["approval_requested", "approval_granted"]
