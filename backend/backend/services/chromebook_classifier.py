"""Chromebook-safe evaluation service for the student extension."""

from __future__ import annotations

import asyncio
import logging

from backend.config import settings
from backend.demo.classifier_overrides import lookup_override
from local_agent.config import AgentConfig
from local_agent.intervention.selector import select_intervention
from local_agent.model_client.schemas import (
    ActivitySnapshot,
    AlignmentState,
    AssignmentContext,
    ClassificationResult,
)
from local_agent.pipeline.classifier import ClassificationPipeline
from local_agent.pipeline.pre_filter import check as pre_filter_check

logger = logging.getLogger(__name__)

_DEMO_CLASSIFY_TIMEOUT_S = 10.0


async def _classify(
    snapshot: ActivitySnapshot,
    assignment: AssignmentContext,
) -> ClassificationResult:
    pre_result = pre_filter_check(snapshot, assignment)
    if pre_result.is_definitive and pre_result.result is not None:
        return pre_result.result

    config = AgentConfig()
    has_model = bool(config.anthropic_api_key) or bool(config.gcp_project)
    if not has_model and not config.mock_mode:
        logger.info(
            "No model backend configured for Chromebook evaluation; "
            "falling back to a conservative local result.",
        )
        return ClassificationResult(
            state=AlignmentState.plausibly_related,
            confidence=0.45,
            suggested_intervention="Stay focused on the current assignment.",
            reasoning="No model backend configured and pre-filter was inconclusive.",
        )

    pipeline = ClassificationPipeline(config)
    return await pipeline.classify(snapshot, assignment)


async def classify_snapshot(
    *,
    app_name: str,
    window_title: str,
    url: str | None,
    screenshot_b64: str | None,
    assignment: AssignmentContext,
    shortcut_count_in_session: int,
) -> tuple[ClassificationResult, object]:
    """Classify a Chromebook browser snapshot and derive an intervention."""

    snapshot = ActivitySnapshot(
        screenshot_b64=screenshot_b64,
        app_name=app_name,
        window_title=window_title,
        url=url,
    )

    override = lookup_override(url) if settings.demo_mode else None
    if override is not None:
        try:
            result = await asyncio.wait_for(
                _classify(snapshot, assignment),
                timeout=_DEMO_CLASSIFY_TIMEOUT_S,
            )
        except Exception as exc:  # noqa: BLE001 — demo circuit breaker
            logger.warning(
                "demo_override_fired: url=%s reason=%s", url, exc,
            )
            result = override
    else:
        result = await _classify(snapshot, assignment)

    decision = select_intervention(result, shortcut_count_in_session)
    return result, decision
