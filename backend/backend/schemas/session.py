"""Pydantic schemas for Session create/update/response."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

from backend.schemas.assignment import AssignmentResponse
from backend.schemas.child import ChildResponse


class SessionCreate(BaseModel):
    child_id: str
    assignment_id: str


class SessionUpdate(BaseModel):
    status: Literal["idle", "active", "paused", "ended"] | None = None
    ended_at: datetime | None = None


class SessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    child_id: str
    assignment_id: str
    started_at: datetime
    ended_at: datetime | None = None
    status: str
    child: ChildResponse | None = None
    assignment: AssignmentResponse | None = None
