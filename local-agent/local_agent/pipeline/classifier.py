"""Main classification pipeline: pre-filter → LLM → result."""

from __future__ import annotations

import logging

from local_agent.config import AgentConfig, get_config
from local_agent.model_client.schemas import (
    ActivitySnapshot,
    AssignmentContext,
    ClassificationResult,
)
from local_agent.pipeline.pre_filter import check as pre_filter_check

logger = logging.getLogger(__name__)


def _pick_backend(config: AgentConfig) -> str:
    if config.model_backend != "auto":
        return config.model_backend
    if config.anthropic_api_key:
        return "claude"
    if config.gcp_project:
        return "gemini"
    return "claude"  # legacy default; will raise at call time if no key


class ClassificationPipeline:
    """Two-stage classification: cheap local rules first, then LLM."""

    def __init__(self, config: AgentConfig | None = None) -> None:
        self._config = config or get_config()
        self._backend = _pick_backend(self._config)
        if self._backend == "gemini":
            from local_agent.model_client.gemini import GeminiClient

            self._client = GeminiClient(self._config)
        else:
            from local_agent.model_client.claude import ClaudeClient

            self._client = ClaudeClient(self._config)

    async def classify(
        self,
        snapshot: ActivitySnapshot,
        assignment: AssignmentContext,
    ) -> ClassificationResult:
        """Classify the current activity against the assignment context."""

        if self._config.prefilter_enabled:
            pre_result = pre_filter_check(snapshot, assignment)
            if pre_result.is_definitive and pre_result.result is not None:
                logger.info(
                    "Pre-filter definitive: state=%s confidence=%.2f",
                    pre_result.result.state.value,
                    pre_result.result.confidence,
                )
                return pre_result.result

        logger.info("Calling %s for classification", self._backend)
        result = await self._client.classify_alignment(snapshot, assignment)
        logger.info(
            "%s classification: state=%s confidence=%.2f",
            self._backend,
            result.state.value,
            result.confidence,
        )
        return result
