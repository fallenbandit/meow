"""Gemini (Vertex AI) classification client.

Uses gcloud Application Default Credentials — no API key required. Mirrors the
public interface of `ClaudeClient` so `ClassificationPipeline` can swap
backends without further changes.
"""

from __future__ import annotations

import base64
import json
import logging
import re
from pathlib import Path

from google import genai
from google.genai import types

from local_agent.config import AgentConfig, get_config
from local_agent.model_client.schemas import (
    ActivitySnapshot,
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
    raw = raw.strip()
    m = _FENCE_RE.match(raw)
    if m:
        raw = m.group(1)
    if not raw.lstrip().startswith("{"):
        inner = _JSON_OBJECT_RE.search(raw)
        if inner:
            raw = inner.group(0)
    return raw


class GeminiClient:
    """Vertex AI Gemini client using Application Default Credentials."""

    def __init__(self, config: AgentConfig | None = None) -> None:
        self._config = config or get_config()
        if not self._config.gcp_project:
            raise RuntimeError(
                "MENTOROS_GCP_PROJECT not set. Run `gcloud config get-value project` "
                "and export it, or enable mock_mode=True."
            )
        self._client = genai.Client(
            vertexai=True,
            project=self._config.gcp_project,
            location=self._config.gcp_location,
        )

    async def classify_alignment(
        self,
        snapshot: ActivitySnapshot,
        assignment: AssignmentContext,
    ) -> ClassificationResult:
        return await self._call("alignment.txt", snapshot, assignment)

    async def classify_shortcut(
        self,
        snapshot: ActivitySnapshot,
        assignment: AssignmentContext,
    ) -> ClassificationResult:
        return await self._call("shortcut.txt", snapshot, assignment)

    async def _call(
        self,
        prompt_file: str,
        snapshot: ActivitySnapshot,
        assignment: AssignmentContext,
    ) -> ClassificationResult:
        system_prompt = _load_prompt(prompt_file)

        parts: list[types.Part] = []
        if snapshot.screenshot_b64:
            parts.append(
                types.Part.from_bytes(
                    data=base64.b64decode(snapshot.screenshot_b64),
                    mime_type="image/png",
                )
            )
        parts.append(
            types.Part.from_text(
                text=(
                    f"## Assignment Context\n"
                    f"{assignment.model_dump_json(indent=2)}\n\n"
                    f"## Current Activity\n"
                    f"- Application: {snapshot.app_name}\n"
                    f"- Window Title: {snapshot.window_title}\n"
                    f"- URL: {snapshot.url or 'N/A'}\n"
                )
            )
        )

        response = await self._client.aio.models.generate_content(
            model=self._config.gemini_model,
            contents=[types.Content(role="user", parts=parts)],
            config=types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=0,
                response_mime_type="application/json",
            ),
        )

        raw = _extract_json(response.text or "")
        data = json.loads(raw)
        return ClassificationResult(**data)
