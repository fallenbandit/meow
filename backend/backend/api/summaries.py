"""Summary generation and retrieval endpoints."""

import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from backend.database import get_session
from backend.models.event import Event
from backend.models.session import Session
from backend.models.summary import Summary
from backend.schemas.summary import SummaryResponse
from backend.services.summary_generator import generate_summary

logger = logging.getLogger(__name__)
router = APIRouter(tags=["summaries"])


@router.post("/sessions/{session_id}/summary", response_model=SummaryResponse, status_code=201)
async def create_summary(
    session_id: str,
    db: AsyncSession = Depends(get_session),
) -> Summary:
    # Eager-load session.child so generate_summary can safely read child.name
    # without triggering a lazy load outside an async context.
    result = await db.execute(
        select(Session)
        .options(selectinload(Session.child))
        .where(Session.id == session_id)
    )
    session = result.scalar_one_or_none()
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    # Check for existing summary.
    existing = await db.execute(select(Summary).where(Summary.session_id == session_id))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(status_code=409, detail="Summary already exists for this session")

    events_result = await db.execute(
        select(Event).where(Event.session_id == session_id).order_by(Event.timestamp)
    )
    events = list(events_result.scalars().all())

    data = generate_summary(session, events)
    summary = Summary(session_id=session_id, **data)
    db.add(summary)
    await db.commit()
    await db.refresh(summary)
    logger.info("Generated summary %s for session %s", summary.id, session_id)
    return summary


@router.get("/sessions/{session_id}/summary", response_model=SummaryResponse)
async def get_summary(
    session_id: str,
    db: AsyncSession = Depends(get_session),
) -> Summary:
    result = await db.execute(select(Summary).where(Summary.session_id == session_id))
    summary = result.scalar_one_or_none()
    if summary is None:
        raise HTTPException(status_code=404, detail="Summary not found")
    return summary
