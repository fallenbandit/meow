"""Pydantic schemas for classification requests and responses."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field


class AlignmentState(str, Enum):
    on_task = "on_task"
    plausibly_related = "plausibly_related"
    off_task = "off_task"
    shortcut_seeking = "shortcut_seeking"
    needs_parent_approval = "needs_parent_approval"


class ClassificationResult(BaseModel):
    state: AlignmentState
    confidence: float = Field(ge=0.0, le=1.0)
    suggested_intervention: str | None = None
    trigger_parent_request: bool = False
    reasoning: str | None = None  # internal, not shown to child


class AssignmentContext(BaseModel):
    title: str
    subject: str
    description: str | None = None
    allowed_resources: list[str] = Field(default_factory=list)
    expected_deliverable: str | None = None


class ActivitySnapshot(BaseModel):
    screenshot_b64: str | None = None
    app_name: str
    window_title: str
    url: str | None = None
    timestamp: datetime = Field(default_factory=datetime.now)


class PreFilterResult(BaseModel):
    """Result from the cheap local pre-filter stage."""

    is_definitive: bool
    result: ClassificationResult | None = None
