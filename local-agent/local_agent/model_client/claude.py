"""Anthropic Claude API client with vision support."""

from __future__ import annotations

import asyncio
import json
import logging
import re
from pathlib import Path

import anthropic

from local_agent.config import AgentConfig, get_config
from local_agent.model_client.schemas import (
    ActivitySnapshot,
    AlignmentState,
    AssignmentContext,
    ClassificationResult,
)

logger = logging.getLogger(__name__)

_PROMPT_DIR = Path(__file__).resolve().parent.parent / "prompts"

_FENCE_RE = re.compile(r"^```(?:json)?\s*(.*?)\s*```$", re.DOTALL)
_JSON_OBJECT_RE = re.compile(r"\{.*\}", re.DOTALL)


def _load_prompt(name: str) -> str:
    return (_PROMPT_DIR / name).read_text(encoding="utf-8")


def _extract_json(raw: str) -> str:
    """Extract a JSON object from a Claude text response.

    Claude often wraps JSON in markdown fences or prefaces it with prose.
    This strips fences and falls back to finding the first ``{...}`` block.
    """
    raw = raw.strip()
    fence_match = _FENCE_RE.match(raw)
    if fence_match:
        raw = fence_match.group(1)
    if not raw.lstrip().startswith("{"):
        m = _JSON_OBJECT_RE.search(raw)
        if m:
            raw = m.group(0)
    return raw


class ClaudeClient:
    """Thin wrapper around the Anthropic SDK for classification calls."""

    def __init__(self, config: AgentConfig | None = None) -> None:
        self._config = config or get_config()
        if not self._config.mock_mode:
            if not self._config.anthropic_api_key:
                raise RuntimeError(
                    "MENTOROS_ANTHROPIC_API_KEY is not set. "
                    "Set it in your environment or use mock_mode=True."
                )
            self._client = anthropic.AsyncAnthropic(
                api_key=self._config.anthropic_api_key,
            )

    # -- public API ----------------------------------------------------------

    async def classify_alignment(
        self,
        snapshot: ActivitySnapshot,
        assignment: AssignmentContext,
    ) -> ClassificationResult:
        if self._config.mock_mode:
            return self._mock_classify(snapshot, assignment)
        return await self._call_api(
            prompt_file="alignment.txt",
            snapshot=snapshot,
            assignment=assignment,
        )

    async def classify_shortcut(
        self,
        snapshot: ActivitySnapshot,
        assignment: AssignmentContext,
    ) -> ClassificationResult:
        if self._config.mock_mode:
            return self._mock_classify(snapshot, assignment)
        return await self._call_api(
            prompt_file="shortcut.txt",
            snapshot=snapshot,
            assignment=assignment,
        )

    # -- internals -----------------------------------------------------------

    async def _call_api(
        self,
        prompt_file: str,
        snapshot: ActivitySnapshot,
        assignment: AssignmentContext,
    ) -> ClassificationResult:
        system_prompt = _load_prompt(prompt_file)

        user_content: list[dict] = []

        # Optionally attach the screenshot as a base64 image.
        if snapshot.screenshot_b64:
            user_content.append(
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": "image/png",
                        "data": snapshot.screenshot_b64,
                    },
                }
            )

        text_block = (
            f"## Assignment Context\n"
            f"{assignment.model_dump_json(indent=2)}\n\n"
            f"## Current Activity\n"
            f"- Application: {snapshot.app_name}\n"
            f"- Window Title: {snapshot.window_title}\n"
            f"- URL: {snapshot.url or 'N/A'}\n"
        )
        user_content.append({"type": "text", "text": text_block})

        last_error: Exception | None = None
        for attempt in range(self._config.max_retries):
            try:
                response = await self._client.messages.create(
                    model=self._config.anthropic_model,
                    max_tokens=512,
                    system=system_prompt,
                    messages=[{"role": "user", "content": user_content}],
                )
                raw = _extract_json(response.content[0].text)
                data = json.loads(raw)
                return ClassificationResult(**data)
            except (
                anthropic.APIConnectionError,
                anthropic.RateLimitError,
                anthropic.APIStatusError,
            ) as exc:
                # Only retry on 5xx (transient server errors). 4xx client
                # errors are deterministic and should fail fast.
                if (
                    isinstance(exc, anthropic.APIStatusError)
                    and exc.status_code < 500
                ):
                    raise
                last_error = exc
                delay = self._config.retry_base_delay * (2**attempt)
                logger.warning(
                    "Claude API attempt %d failed: %s — retrying in %.1fs",
                    attempt + 1,
                    exc,
                    delay,
                )
                await asyncio.sleep(delay)

        logger.error("All %d Claude API attempts failed", self._config.max_retries)
        raise RuntimeError(
            f"Claude API call failed after {self._config.max_retries} retries"
        ) from last_error

    # -- mock mode -----------------------------------------------------------

    @staticmethod
    def _mock_classify(
        snapshot: ActivitySnapshot,
        assignment: AssignmentContext,
    ) -> ClassificationResult:
        """Return a deterministic canned response for demo/testing."""
        title_lower = snapshot.window_title.lower()
        url_lower = (snapshot.url or "").lower()

        if any(
            kw in title_lower
            for kw in ("answer key", "chegg", "brainly", "solve for me")
        ):
            return ClassificationResult(
                state=AlignmentState.shortcut_seeking,
                confidence=0.92,
                suggested_intervention="Try working through the problem yourself first.",
                reasoning="Mock: title contains shortcut keywords",
            )

        if any(
            kw in title_lower
            for kw in ("instagram", "tiktok", "fortnite", "roblox")
        ):
            return ClassificationResult(
                state=AlignmentState.off_task,
                confidence=0.95,
                suggested_intervention="This looks unrelated to your assignment.",
                reasoning="Mock: title contains off-task keywords",
            )

        subject_lower = assignment.subject.lower()
        if subject_lower and any(kw in title_lower for kw in subject_lower.split()):
            return ClassificationResult(
                state=AlignmentState.on_task,
                confidence=0.88,
                reasoning="Mock: title contains subject keywords",
            )

        if any(d in url_lower for d in ("khanacademy.org", "wikipedia.org")):
            return ClassificationResult(
                state=AlignmentState.plausibly_related,
                confidence=0.70,
                reasoning="Mock: URL is a known educational domain",
            )

        return ClassificationResult(
            state=AlignmentState.plausibly_related,
            confidence=0.55,
            reasoning="Mock: default uncertain classification",
        )
