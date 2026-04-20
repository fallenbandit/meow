"""Session endpoints: start, list, get, update."""

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_session
from backend.models.assignment import Assignment
from backend.models.child import Child
from backend.models.session import Session
from backend.schemas.session import SessionCreate, SessionUpdate, SessionResponse
from backend.services.notification import manager

logger = logging.getLogger(__name__)
router = APIRouter(tags=["sessions"])


@router.post("/sessions", response_model=SessionResponse, status_code=201)
async def create_session(
    body: SessionCreate,
    db: AsyncSession = Depends(get_session),
) -> Session:
    # Explicitly validate the FKs so callers get a clean 404 instead of a
    # 500 from a downstream IntegrityError. (SQLite FK enforcement is on,
    # see backend.database._enable_fk.)
    child_exists = (
        await db.execute(select(Child.id).where(Child.id == body.child_id))
    ).scalar_one_or_none()
    if child_exists is None:
        raise HTTPException(status_code=404, detail="Child not found")
    assignment_exists = (
        await db.execute(select(Assignment.id).where(Assignment.id == body.assignment_id))
    ).scalar_one_or_none()
    if assignment_exists is None:
        raise HTTPException(status_code=404, detail="Assignment not found")

    session = Session(child_id=body.child_id, assignment_id=body.assignment_id)
    db.add(session)
    await db.commit()
    await db.refresh(session)
    logger.info("Started session %s", session.id)
    await manager.broadcast({"type": "session_started", "session_id": session.id})
    return session


@router.get("/sessions", response_model=list[SessionResponse])
async def list_sessions(
    status: str | None = Query(None),
    db: AsyncSession = Depends(get_session),
) -> list[Session]:
    stmt = select(Session)
    if status:
        stmt = stmt.where(Session.status == status)
    stmt = stmt.order_by(Session.started_at.desc())
    result = await db.execute(stmt)
    return list(result.scalars().all())


@router.get("/sessions/{session_id}", response_model=SessionResponse)
async def get_session_by_id(
    session_id: str,
    db: AsyncSession = Depends(get_session),
) -> Session:
    result = await db.execute(select(Session).where(Session.id == session_id))
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@router.patch("/sessions/{session_id}", response_model=SessionResponse)
async def update_session(
    session_id: str,
    body: SessionUpdate,
    db: AsyncSession = Depends(get_session),
) -> Session:
    result = await db.execute(select(Session).where(Session.id == session_id))
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    if body.status is not None:
        session.status = body.status
    if body.ended_at is not None:
        session.ended_at = body.ended_at
    elif body.status == "ended" and session.ended_at is None:
        session.ended_at = datetime.now(timezone.utc)

    await db.commit()
    await db.refresh(session)
    logger.info("Updated session %s to status=%s", session.id, session.status)
    await manager.broadcast({"type": "session_updated", "session_id": session.id, "status": session.status})
    return session
