"""Pydantic schemas for Summary."""

from pydantic import BaseModel, ConfigDict


class SummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    aligned_minutes: float
    drift_count: int
    shortcut_count: int
    approval_count: int
    narrative: str
