"""Pydantic schemas for Intervention."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class InterventionCreate(BaseModel):
    session_id: str
    event_id: str | None = None
    intervention_type: str
    message: str
    shown_at: datetime | None = None


class InterventionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    event_id: str | None = None
    intervention_type: str
    message: str
    shown_at: datetime
