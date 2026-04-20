"""Approval request endpoints."""

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_session
from backend.models.event import Event
from backend.models.approval import ApprovalRequest
from backend.models.session import Session
from backend.schemas.approval import ApprovalCreate, ApprovalResolve, ApprovalResponse
from backend.services.notification import manager

logger = logging.getLogger(__name__)
router = APIRouter(tags=["approvals"])


@router.post("/approvals", response_model=ApprovalResponse, status_code=201)
async def create_approval(
    body: ApprovalCreate,
    db: AsyncSession = Depends(get_session),
) -> ApprovalRequest:
    session_exists = (
        await db.execute(select(Session.id).where(Session.id == body.session_id))
    ).scalar_one_or_none()
    if session_exists is None:
        raise HTTPException(status_code=404, detail="Session not found")

    approval = ApprovalRequest(
        session_id=body.session_id,
        requested_target=body.requested_target,
        child_reason=body.child_reason,
        screenshot_ref_temporary=body.screenshot_ref_temporary,
    )
    db.add(approval)
    db.add(
        Event(
            session_id=body.session_id,
            event_type="approval_requested",
            screen_context=body.requested_target,
            active_window_title=body.requested_target,
            state="pending",
        )
    )
    await db.commit()
    await db.refresh(approval)
    logger.info("Created approval request %s", approval.id)
    await manager.broadcast({
        "type": "approval_requested",
        "approval_id": approval.id,
        "session_id": approval.session_id,
        "requested_target": approval.requested_target,
    })
    return approval


@router.get("/approvals", response_model=list[ApprovalResponse])
async def list_approvals(
    status: str | None = Query(None),
    session_id: str | None = Query(None),
    db: AsyncSession = Depends(get_session),
) -> list[ApprovalRequest]:
    stmt = select(ApprovalRequest)
    if status:
        stmt = stmt.where(ApprovalRequest.status == status)
    if session_id:
        stmt = stmt.where(ApprovalRequest.session_id == session_id)
    stmt = stmt.order_by(ApprovalRequest.created_at.desc())
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.patch("/approvals/{approval_id}", response_model=ApprovalResponse)
async def resolve_approval(
    approval_id: str,
    body: ApprovalResolve,
    db: AsyncSession = Depends(get_session),
) -> ApprovalRequest:
    result = await db.execute(
        select(ApprovalRequest).where(ApprovalRequest.id == approval_id)
    )
    approval = result.scalar_one_or_none()
    if approval is None:
        raise HTTPException(status_code=404, detail="Approval request not found")

    approval.status = body.status
    approval.parent_response = body.parent_response
    approval.resolved_at = datetime.now(timezone.utc)

    # Clear temporary screenshot on resolution.
    approval.screenshot_ref_temporary = None
    db.add(
        Event(
            session_id=approval.session_id,
            event_type=(
                "approval_granted"
                if body.status in {"approved_once", "approved_session"}
                else "approval_denied"
            ),
            screen_context=approval.requested_target,
            active_window_title=approval.requested_target,
            state=body.status,
        )
    )

    await db.commit()
    await db.refresh(approval)
    logger.info("Resolved approval %s with status=%s", approval.id, approval.status)
    await manager.broadcast({
        "type": "approval_resolved",
        "approval_id": approval.id,
        "status": approval.status,
    })
    return approval
