"""Shortcut-seeking detection combining rules and model classification."""

from __future__ import annotations

import logging

from local_agent.model_client.schemas import (
    ActivitySnapshot,
    AlignmentState,
    AssignmentContext,
    ClassificationResult,
)
from local_agent.rules.keyword_rules import check_shortcut_patterns
from local_agent.rules.domain_rules import DomainCategory, classify_domain

logger = logging.getLogger(__name__)


def detect_shortcut(
    snapshot: ActivitySnapshot,
    assignment: AssignmentContext,
) -> ClassificationResult | None:
    """Check for obvious shortcut-seeking using local rules only.

    Returns a ClassificationResult if shortcut-seeking is detected,
    or None if no definitive signal is found.
    """
    combined_text = f"{snapshot.window_title} {snapshot.url or ''}"

    # Check keyword patterns
    match = check_shortcut_patterns(combined_text)
    if match:
        logger.info("Shortcut detected via keyword: %s", match.pattern)
        return ClassificationResult(
            state=AlignmentState.shortcut_seeking,
            confidence=match.confidence,
            suggested_intervention="Try working through this problem yourself first.",
            reasoning=f"Keyword pattern match: '{match.pattern}'",
        )

    # Check answer-farm domains
    if snapshot.url:
        domain_cat = classify_domain(snapshot.url, assignment.allowed_resources)
        if domain_cat == DomainCategory.answer_farm:
            logger.info("Shortcut detected via answer-farm domain")
            return ClassificationResult(
                state=AlignmentState.shortcut_seeking,
                confidence=0.88,
                suggested_intervention="Try this approved explainer before looking for the answer.",
                reasoning="URL is a known answer-farm domain",
            )

    return None
