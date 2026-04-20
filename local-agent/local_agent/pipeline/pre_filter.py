"""Cheap local pre-filter checks before expensive API calls."""

from __future__ import annotations

import logging

from local_agent.model_client.schemas import (
    ActivitySnapshot,
    AlignmentState,
    AssignmentContext,
    ClassificationResult,
    PreFilterResult,
)
from local_agent.rules.domain_rules import DomainCategory, classify_domain
from local_agent.rules.keyword_rules import check_shortcut_patterns
from local_agent.rules.window_rules import (
    classify_app,
    title_looks_like_deliverable,
    title_matches_assignment,
)

logger = logging.getLogger(__name__)


def check(
    snapshot: ActivitySnapshot,
    assignment: AssignmentContext,
) -> PreFilterResult:
    """Run cheap local heuristics and return a definitive result if possible.

    The goal is to avoid expensive Claude API calls for obvious cases:
    - Known off-task apps (games, social media)
    - Known shortcut-seeking patterns in window title
    - Known answer-farm domains
    - Clear on-task signals (editing the deliverable)
    """

    # 1. Check for shortcut-seeking keywords in window title
    combined_text = f"{snapshot.window_title} {snapshot.url or ''}"
    shortcut_match = check_shortcut_patterns(combined_text)
    if shortcut_match:
        logger.info("Pre-filter: shortcut pattern detected — %s", shortcut_match.pattern)
        return PreFilterResult(
            is_definitive=True,
            result=ClassificationResult(
                state=AlignmentState.shortcut_seeking,
                confidence=shortcut_match.confidence,
                suggested_intervention="Try working through this problem yourself first.",
                reasoning=f"Pre-filter: matched shortcut pattern '{shortcut_match.pattern}'",
            ),
        )

    # 2. Check app name for obvious off-task apps
    app_state = classify_app(snapshot.app_name)
    if app_state == AlignmentState.off_task:
        logger.info("Pre-filter: off-task app detected — %s", snapshot.app_name)
        return PreFilterResult(
            is_definitive=True,
            result=ClassificationResult(
                state=AlignmentState.off_task,
                confidence=0.95,
                suggested_intervention="This looks unrelated to your assignment.",
                reasoning=f"Pre-filter: '{snapshot.app_name}' is a known off-task app",
            ),
        )

    # 3. Check domain if URL is available
    domain_cat: DomainCategory | None = None
    if snapshot.url:
        domain_cat = classify_domain(snapshot.url, assignment.allowed_resources)
        if domain_cat == DomainCategory.answer_farm:
            logger.info("Pre-filter: answer-farm domain detected")
            return PreFilterResult(
                is_definitive=True,
                result=ClassificationResult(
                    state=AlignmentState.shortcut_seeking,
                    confidence=0.88,
                    suggested_intervention="Try this approved explainer before looking for the answer.",
                    trigger_parent_request=False,
                    reasoning="Pre-filter: URL domain is a known answer-farm",
                ),
            )
        if domain_cat == DomainCategory.off_task:
            logger.info("Pre-filter: off-task domain detected")
            return PreFilterResult(
                is_definitive=True,
                result=ClassificationResult(
                    state=AlignmentState.off_task,
                    confidence=0.90,
                    suggested_intervention="This looks unrelated to your assignment.",
                    reasoning="Pre-filter: URL domain is known off-task",
                ),
            )

    # 4. Check for clear on-task signals
    if app_state == AlignmentState.on_task:
        if title_matches_assignment(snapshot.window_title, assignment.title):
            logger.info("Pre-filter: on-task app + title match")
            return PreFilterResult(
                is_definitive=True,
                result=ClassificationResult(
                    state=AlignmentState.on_task,
                    confidence=0.90,
                    reasoning="Pre-filter: productivity app with assignment-matching title",
                ),
            )
        if title_looks_like_deliverable(snapshot.window_title):
            return PreFilterResult(
                is_definitive=True,
                result=ClassificationResult(
                    state=AlignmentState.on_task,
                    confidence=0.85,
                    reasoning="Pre-filter: window title looks like a deliverable",
                ),
            )

    # 5. Plausibly related reference apps
    if app_state == AlignmentState.plausibly_related:
        return PreFilterResult(
            is_definitive=True,
            result=ClassificationResult(
                state=AlignmentState.plausibly_related,
                confidence=0.70,
                reasoning=f"Pre-filter: '{snapshot.app_name}' is a reference/utility app",
            ),
        )

    # 6. Browser on an educational domain with a title matching the assignment.
    # classify_app returns None for browsers (needs URL/title inspection), so
    # this is how we bypass an unnecessary Claude call for clear on-task cases.
    if (
        app_state is None
        and domain_cat == DomainCategory.educational
        and title_matches_assignment(snapshot.window_title, assignment.title)
    ):
        logger.info("Pre-filter: browser + educational domain + title match")
        return PreFilterResult(
            is_definitive=True,
            result=ClassificationResult(
                state=AlignmentState.on_task,
                confidence=0.85,
                reasoning="Pre-filter: browser on educational domain matching assignment",
            ),
        )

    # No definitive local signal — pass to Claude API
    logger.debug("Pre-filter: no definitive result, deferring to model")
    return PreFilterResult(is_definitive=False)
