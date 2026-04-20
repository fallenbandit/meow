"""Pydantic schemas for ApprovalRequest create/resolve."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class ApprovalCreate(BaseModel):
    session_id: str
    requested_target: str
    child_reason: str | None = None
    screenshot_ref_temporary: str | None = None


class ApprovalResolve(BaseModel):
    status: Literal["approved_once", "approved_session", "denied"]
    parent_response: str | None = None


class ApprovalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    requested_target: str
    child_reason: str | None = None
    screenshot_ref_temporary: str | None = None
    status: str
    parent_response: str | None = None
    created_at: datetime
    resolved_at: datetime | None = None
