"""Schemas for Chromebook and Chrome extension evaluation flows."""

from pydantic import BaseModel, ConfigDict

from backend.schemas.approval import ApprovalResponse
from backend.schemas.assignment import AssignmentResponse
from local_agent.model_client.schemas import ClassificationResult


class ChromebookSnapshotCreate(BaseModel):
    session_id: str
    app_name: str = "Google Chrome"
    window_title: str
    url: str | None = None
    screenshot_b64: str | None = None


class ChromebookInterventionResponse(BaseModel):
    should_intervene: bool
    intervention_type: str | None = None
    message: str | None = None
    trigger_parent_request: bool = False
    requires_explicit_child_request: bool = False


class ChromebookEvaluationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    session_id: str
    assignment: AssignmentResponse
    classification: ClassificationResult
    intervention: ChromebookInterventionResponse
    pending_approval: ApprovalResponse | None = None
