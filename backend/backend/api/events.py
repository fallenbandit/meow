"""Event ingestion endpoints."""

import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_session
from backend.models.event import Event
from backend.models.session import Session
from backend.schemas.event import EventCreate, EventResponse

logger = logging.getLogger(__name__)
router = APIRouter(tags=["events"])


@router.post("/events", response_model=list[EventResponse], status_code=201)
async def ingest_events(
    body: list[EventCreate],
    db: AsyncSession = Depends(get_session),
) -> list[Event]:
    # Pre-flight: every referenced session must exist. Validate all unique
    # session_ids in a single query so a batch with a bogus FK is rejected
    # cleanly with 404 before we start inserting.
    unique_session_ids = {item.session_id for item in body}
    if unique_session_ids:
        result = await db.execute(
            select(Session.id).where(Session.id.in_(unique_session_ids))
        )
        missing = unique_session_ids - set(result.scalars().all())
        if missing:
            raise HTTPException(
                status_code=404,
                detail=f"Unknown session_id(s): {sorted(missing)}",
            )

    events: list[Event] = []
    for item in body:
        event = Event(
            session_id=item.session_id,
            timestamp=item.timestamp or datetime.now(timezone.utc),
            event_type=item.event_type,
            screen_context=item.screen_context,
            active_window_title=item.active_window_title,
            state=item.state,
            confidence=item.confidence,
        )
        db.add(event)
        events.append(event)
    await db.commit()
    for event in events:
        await db.refresh(event)
    logger.info("Ingested %d events", len(events))
    return events


@router.get("/sessions/{session_id}/events", response_model=list[EventResponse])
async def get_session_events(
    session_id: str,
    db: AsyncSession = Depends(get_session),
) -> list[Event]:
    result = await db.execute(
        select(Event).where(Event.session_id == session_id).order_by(Event.timestamp)
    )
    return list(result.scalars().all())
