"""Tests for Claude client JSON parsing tolerance."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from local_agent.config import AgentConfig
from local_agent.model_client.claude import ClaudeClient, _extract_json
from local_agent.model_client.schemas import (
    ActivitySnapshot,
    AlignmentState,
    AssignmentContext,
)


def _text_block(text: str):
    return type("T", (), {"text": text})()


@pytest.mark.asyncio
async def test_fenced_json_response() -> None:
    config = AgentConfig(
        mock_mode=False,
        anthropic_api_key="test",
        prefilter_enabled=False,
    )
    client = ClaudeClient(config)
    mock_response = AsyncMock()
    mock_response.content = [
        _text_block('```json\n{"state":"on_task","confidence":0.9}\n```')
    ]
    with patch.object(client, "_client") as m:
        m.messages.create = AsyncMock(return_value=mock_response)
        result = await client.classify_alignment(
            ActivitySnapshot(app_name="X", window_title="Y"),
            AssignmentContext(title="T", subject="S"),
        )
    assert result.state == AlignmentState.on_task


@pytest.mark.asyncio
async def test_json_with_preface_prose() -> None:
    config = AgentConfig(
        mock_mode=False,
        anthropic_api_key="test",
        prefilter_enabled=False,
    )
    client = ClaudeClient(config)
    mock_response = AsyncMock()
    mock_response.content = [
        _text_block(
            'Here is my classification:\n{"state":"off_task","confidence":0.8}\n'
        )
    ]
    with patch.object(client, "_client") as m:
        m.messages.create = AsyncMock(return_value=mock_response)
        result = await client.classify_alignment(
            ActivitySnapshot(app_name="X", window_title="Y"),
            AssignmentContext(title="T", subject="S"),
        )
    assert result.state == AlignmentState.off_task


def test_extract_json_plain() -> None:
    assert _extract_json('{"a":1}') == '{"a":1}'


def test_extract_json_fenced() -> None:
    assert _extract_json('```json\n{"a":1}\n```') == '{"a":1}'


def test_extract_json_fenced_no_lang() -> None:
    assert _extract_json('```\n{"a":1}\n```') == '{"a":1}'


def test_extract_json_with_prose() -> None:
    assert _extract_json('Sure! {"a":1} done.') == '{"a":1}'


def test_missing_api_key_raises() -> None:
    with pytest.raises(RuntimeError, match="MENTOROS_ANTHROPIC_API_KEY"):
        ClaudeClient(AgentConfig(mock_mode=False, anthropic_api_key=""))
