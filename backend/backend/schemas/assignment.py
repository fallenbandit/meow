"""Pydantic schemas for Assignment CRUD."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class AssignmentCreate(BaseModel):
    title: str
    subject: str
    description: str | None = None
    allowed_resources: Any | None = None
    due_date: datetime | None = None
    source_type: str = "manual"


class AssignmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    subject: str
    description: str | None = None
    allowed_resources: Any | None = None
    due_date: datetime | None = None
    source_type: str
    created_at: datetime
