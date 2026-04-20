"""Map classification results to intervention types."""

from __future__ import annotations

import logging
from dataclasses import dataclass

from local_agent.intervention.types import (
    INTERVENTION_MESSAGES,
    InterventionType,
)
from local_agent.model_client.schemas import AlignmentState, ClassificationResult

logger = logging.getLogger(__name__)


@dataclass
class InterventionDecision:
    """The result of deciding whether and how to intervene."""

    should_intervene: bool
    intervention_type: InterventionType | None = None
    message: str | None = None
    trigger_parent_request: bool = False


def select_intervention(
    result: ClassificationResult,
    shortcut_count_in_session: int = 0,
) -> InterventionDecision:
    """Choose an intervention based on the classification result.

    Args:
        result: The classification from the pipeline.
        shortcut_count_in_session: Number of *prior* shortcut offenses
            in this session (i.e. not counting the current one). When
            `>= 2`, escalates from Type B (explanation_redirect) to
            Type C (effort_prompt). So the first shortcut → Type B,
            second → Type B, third+ → Type C.
    """
    if result.state == AlignmentState.on_task:
        return InterventionDecision(should_intervene=False)

    if result.state == AlignmentState.plausibly_related:
        return InterventionDecision(should_intervene=False)

    if result.state == AlignmentState.off_task:
        itype = InterventionType.gentle_redirect
        return InterventionDecision(
            should_intervene=True,
            intervention_type=itype,
            message=result.suggested_intervention or INTERVENTION_MESSAGES[itype],
        )

    if result.state == AlignmentState.shortcut_seeking:
        # Escalate from explanation redirect to effort prompt on repeated offenses
        if shortcut_count_in_session >= 2:
            itype = InterventionType.effort_prompt
        else:
            itype = InterventionType.explanation_redirect
        return InterventionDecision(
            should_intervene=True,
            intervention_type=itype,
            message=result.suggested_intervention or INTERVENTION_MESSAGES[itype],
        )

    if result.state == AlignmentState.needs_parent_approval:
        if result.trigger_parent_request:
            itype = InterventionType.parent_escalation
        else:
            itype = InterventionType.permission_gate
        return InterventionDecision(
            should_intervene=True,
            intervention_type=itype,
            message=INTERVENTION_MESSAGES[itype],
            trigger_parent_request=result.trigger_parent_request,
        )

    # Fallback — should not reach here
    logger.warning("Unexpected state: %s", result.state)
    return InterventionDecision(should_intervene=False)
