"""Tests for intervention selector."""

from local_agent.intervention.selector import select_intervention
from local_agent.intervention.types import InterventionType
from local_agent.model_client.schemas import AlignmentState, ClassificationResult


def test_on_task_no_intervention() -> None:
    result = ClassificationResult(state=AlignmentState.on_task, confidence=0.9)
    decision = select_intervention(result)
    assert not decision.should_intervene


def test_plausibly_related_no_intervention() -> None:
    result = ClassificationResult(state=AlignmentState.plausibly_related, confidence=0.7)
    decision = select_intervention(result)
    assert not decision.should_intervene


def test_off_task_gentle_redirect() -> None:
    result = ClassificationResult(state=AlignmentState.off_task, confidence=0.9)
    decision = select_intervention(result)
    assert decision.should_intervene
    assert decision.intervention_type == InterventionType.gentle_redirect


def test_shortcut_first_offense_explanation() -> None:
    result = ClassificationResult(state=AlignmentState.shortcut_seeking, confidence=0.9)
    decision = select_intervention(result, shortcut_count_in_session=0)
    assert decision.should_intervene
    assert decision.intervention_type == InterventionType.explanation_redirect


def test_shortcut_repeated_effort_prompt() -> None:
    result = ClassificationResult(state=AlignmentState.shortcut_seeking, confidence=0.9)
    decision = select_intervention(result, shortcut_count_in_session=3)
    assert decision.should_intervene
    assert decision.intervention_type == InterventionType.effort_prompt


def test_needs_approval_permission_gate() -> None:
    result = ClassificationResult(
        state=AlignmentState.needs_parent_approval,
        confidence=0.8,
        trigger_parent_request=False,
    )
    decision = select_intervention(result)
    assert decision.should_intervene
    assert decision.intervention_type == InterventionType.permission_gate
    assert not decision.trigger_parent_request


def test_needs_approval_parent_escalation() -> None:
    result = ClassificationResult(
        state=AlignmentState.needs_parent_approval,
        confidence=0.9,
        trigger_parent_request=True,
    )
    decision = select_intervention(result)
    assert decision.should_intervene
    assert decision.intervention_type == InterventionType.parent_escalation
    assert decision.trigger_parent_request
