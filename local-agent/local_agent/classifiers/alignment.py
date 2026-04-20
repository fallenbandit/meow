"""Alignment scoring via the classification pipeline.

This module provides a high-level interface for alignment classification
that wraps the pipeline and adds session-aware context.
"""

from __future__ import annotations

import logging

from local_agent.model_client.schemas import (
    ActivitySnapshot,
    AssignmentContext,
    ClassificationResult,
)
from local_agent.pipeline.classifier import ClassificationPipeline

logger = logging.getLogger(__name__)


class AlignmentScorer:
    """Score how well the current activity aligns with the assignment."""

    def __init__(self, pipeline: ClassificationPipeline) -> None:
        self._pipeline = pipeline
        self._history: list[ClassificationResult] = []

    async def score(
        self,
        snapshot: ActivitySnapshot,
        assignment: AssignmentContext,
    ) -> ClassificationResult:
        """Classify the snapshot and track history."""
        result = await self._pipeline.classify(snapshot, assignment)
        self._history.append(result)
        return result

    @property
    def recent_drift_count(self) -> int:
        """Count off-task or shortcut events in the last 10 classifications."""
        recent = self._history[-10:]
        return sum(
            1
            for r in recent
            if r.state.value in ("off_task", "shortcut_seeking")
        )

    def reset(self) -> None:
        """Clear classification history (e.g. on session start)."""
        self._history.clear()
