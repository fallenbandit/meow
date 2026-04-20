"""Pydantic schemas for Parent CRUD."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ParentCreate(BaseModel):
    name: str
    email: str
    device_token: str | None = None


class ChildNested(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    grade_band: str | None = None
    created_at: datetime


class ParentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    email: str
    device_token: str | None = None
    created_at: datetime
    children: list[ChildNested] = []
