"""Intervention type definitions (Types A-E)."""

from __future__ import annotations

from enum import Enum


class InterventionType(str, Enum):
    gentle_redirect = "gentle_redirect"  # Type A
    explanation_redirect = "explanation_redirect"  # Type B
    effort_prompt = "effort_prompt"  # Type C
    permission_gate = "permission_gate"  # Type D
    parent_escalation = "parent_escalation"  # Type E


INTERVENTION_MESSAGES: dict[InterventionType, str] = {
    InterventionType.gentle_redirect: "This looks unrelated to your assignment.",
    InterventionType.explanation_redirect: "Try this approved explainer before looking for the answer.",
    InterventionType.effort_prompt: "Show your work before searching again.",
    InterventionType.permission_gate: "This is outside your current study session. Request permission?",
    InterventionType.parent_escalation: "Your parent needs to approve this.",
}

# Whether each type requires parent involvement
REQUIRES_PARENT: dict[InterventionType, bool] = {
    InterventionType.gentle_redirect: False,
    InterventionType.explanation_redirect: False,
    InterventionType.effort_prompt: False,
    InterventionType.permission_gate: False,  # offers the option but doesn't auto-send
    InterventionType.parent_escalation: True,
}
