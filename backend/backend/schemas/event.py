"""Pydantic schemas for Event ingestion."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EventCreate(BaseModel):
    session_id: str
    timestamp: datetime | None = None
    event_type: str
    screen_context: str | None = None
    active_window_title: str | None = None
    state: str | None = None
    confidence: float | None = None


class EventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    timestamp: datetime
    event_type: str
    screen_context: str | None = None
    active_window_title: str | None = None
    state: str | None = None
    confidence: float | None = None
