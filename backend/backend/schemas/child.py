"""Pydantic schemas for Child CRUD."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ChildCreate(BaseModel):
    name: str
    grade_band: str | None = None


class ChildResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    grade_band: str | None = None
    parent_id: str
    created_at: datetime
