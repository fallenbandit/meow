"""Chromebook-specific evaluation endpoints for the student extension."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_session
from backend.models.approval import ApprovalRequest
from backend.models.event import Event
from backend.models.session import Session
from backend.schemas.assignment import AssignmentResponse
from backend.schemas.chromebook import (
    ChromebookEvaluationResponse,
    ChromebookInterventionResponse,
    ChromebookSnapshotCreate,
)
from backend.services.chromebook_classifier import classify_snapshot
from local_agent.model_client.schemas import AssignmentContext

logger = logging.getLogger(__name__)
router = APIRouter(tags=["chromebook"])


@router.post(
    "/chromebook/evaluate",
    response_model=ChromebookEvaluationResponse,
    status_code=201,
)
async def evaluate_chromebook_snapshot(
    body: ChromebookSnapshotCreate,
    db: AsyncSession = Depends(get_session),
) -> ChromebookEvaluationResponse:
    result = await db.execute(select(Session).where(Session.id == body.session_id))
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    if session.assignment is None:
        raise HTTPException(status_code=500, detail="Session assignment is unavailable")

    shortcut_count = (
        await db.execute(
            select(func.count())
            .select_from(Event)
            .where(
                Event.session_id == session.id,
                Event.event_type == "shortcut_detected",
            )
        )
    ).scalar_one()

    assignment_ctx = AssignmentContext(
        title=session.assignment.title,
        subject=session.assignment.subject,
        description=session.assignment.description,
        allowed_resources=session.assignment.allowed_resources or [],
        expected_deliverable=None,
    )

    classification, intervention = await classify_snapshot(
        app_name=body.app_name,
        window_title=body.window_title,
        url=body.url,
        screenshot_b64=body.screenshot_b64,
        assignment=assignment_ctx,
        shortcut_count_in_session=shortcut_count,
    )

    now = datetime.now(timezone.utc)
    events: list[Event] = [
        Event(
            session_id=session.id,
            timestamp=now,
            event_type="window_changed",
            screen_context=body.url,
            active_window_title=body.window_title,
        ),
        Event(
            session_id=session.id,
            timestamp=now,
            event_type="alignment_scored",
            screen_context=body.url,
            active_window_title=body.window_title,
            state=classification.state.value,
            confidence=classification.confidence,
        ),
    ]

    if classification.state.value == "shortcut_seeking":
        events.append(
            Event(
                session_id=session.id,
                timestamp=now,
                event_type="shortcut_detected",
                screen_context=body.url,
                active_window_title=body.window_title,
                state=classification.state.value,
                confidence=classification.confidence,
            )
        )
    elif classification.state.value == "off_task":
        events.append(
            Event(
                session_id=session.id,
                timestamp=now,
                event_type="drift_detected",
                screen_context=body.url,
                active_window_title=body.window_title,
                state=classification.state.value,
                confidence=classification.confidence,
            )
        )

    if intervention.should_intervene and intervention.intervention_type is not None:
        events.append(
            Event(
                session_id=session.id,
                timestamp=now,
                event_type="intervention_rendered",
                screen_context=body.url,
                active_window_title=body.window_title,
                state=intervention.intervention_type.value,
            )
        )

    db.add_all(events)
    await db.commit()

    pending_result = await db.execute(
        select(ApprovalRequest)
        .where(
            ApprovalRequest.session_id == session.id,
            ApprovalRequest.status == "pending",
        )
        .order_by(ApprovalRequest.created_at.desc())
    )
    pending_approval = pending_result.scalar_one_or_none()

    return ChromebookEvaluationResponse(
        session_id=session.id,
        assignment=AssignmentResponse.model_validate(session.assignment),
        classification=classification,
        intervention=ChromebookInterventionResponse(
            should_intervene=intervention.should_intervene,
            intervention_type=(
                intervention.intervention_type.value
                if intervention.intervention_type is not None
                else None
            ),
            message=intervention.message,
            trigger_parent_request=intervention.trigger_parent_request,
            requires_explicit_child_request=(
                intervention.intervention_type is not None
                and intervention.intervention_type.value == "permission_gate"
            ),
        ),
        pending_approval=pending_approval,
    )
