"""Tests for the DEMO_MODE circuit breaker wrapping the real classifier."""

from __future__ import annotations

import asyncio

import pytest

from backend.config import settings
from backend.demo.classifier_overrides import lookup_override
from backend.services import chromebook_classifier
from local_agent.model_client.schemas import (
    AlignmentState,
    AssignmentContext,
    ClassificationResult,
)


@pytest.fixture
def assignment() -> AssignmentContext:
    return AssignmentContext(
        title="Demo geometry worksheet",
        description="Triangles and angles, problems 1-15.",
        subject="geometry",
    )


@pytest.fixture(autouse=True)
def demo_mode_on(monkeypatch):
    monkeypatch.setattr(settings, "demo_mode", True)


@pytest.mark.asyncio
async def test_real_classifier_wins_when_fast(monkeypatch, assignment):
    fake = ClassificationResult(
        state=AlignmentState.on_task,
        confidence=0.99,
        reasoning="real_classifier_fast",
    )

    async def fake_classify(snapshot, assignment_in):
        return fake

    monkeypatch.setattr(chromebook_classifier, "_classify", fake_classify)

    result, _decision = await chromebook_classifier.classify_snapshot(
        app_name="Chrome",
        window_title="On-task",
        url="http://localhost:4100/on-task.html",
        screenshot_b64=None,
        assignment=assignment,
        shortcut_count_in_session=0,
    )
    assert result.reasoning == "real_classifier_fast"


@pytest.mark.asyncio
async def test_override_fires_on_timeout(monkeypatch, assignment):
    async def hang(snapshot, assignment_in):
        await asyncio.sleep(5)
        raise AssertionError("should have timed out")

    monkeypatch.setattr(chromebook_classifier, "_classify", hang)
    monkeypatch.setattr(chromebook_classifier, "_DEMO_CLASSIFY_TIMEOUT_S", 0.01)

    result, _decision = await chromebook_classifier.classify_snapshot(
        app_name="Chrome",
        window_title="Answer farm",
        url="http://localhost:4100/shortcut.html",
        screenshot_b64=None,
        assignment=assignment,
        shortcut_count_in_session=0,
    )
    assert result.state == AlignmentState.shortcut_seeking
    assert result.reasoning and result.reasoning.startswith("demo_override")


@pytest.mark.asyncio
async def test_override_fires_on_exception(monkeypatch, assignment):
    async def boom(snapshot, assignment_in):
        raise RuntimeError("claude down")

    monkeypatch.setattr(chromebook_classifier, "_classify", boom)

    result, _decision = await chromebook_classifier.classify_snapshot(
        app_name="Chrome",
        window_title="Drift",
        url="http://localhost:4100/drift.html",
        screenshot_b64=None,
        assignment=assignment,
        shortcut_count_in_session=0,
    )
    assert result.state == AlignmentState.off_task


@pytest.mark.asyncio
async def test_unknown_url_propagates_exception(monkeypatch, assignment):
    async def boom(snapshot, assignment_in):
        raise RuntimeError("claude down")

    monkeypatch.setattr(chromebook_classifier, "_classify", boom)

    with pytest.raises(RuntimeError, match="claude down"):
        await chromebook_classifier.classify_snapshot(
            app_name="Chrome",
            window_title="Unknown",
            url="http://example.com/other.html",
            screenshot_b64=None,
            assignment=assignment,
            shortcut_count_in_session=0,
        )


@pytest.mark.asyncio
async def test_demo_mode_off_bypasses_override(monkeypatch, assignment):
    monkeypatch.setattr(settings, "demo_mode", False)

    async def boom(snapshot, assignment_in):
        raise RuntimeError("claude down")

    monkeypatch.setattr(chromebook_classifier, "_classify", boom)

    with pytest.raises(RuntimeError, match="claude down"):
        await chromebook_classifier.classify_snapshot(
            app_name="Chrome",
            window_title="Shortcut",
            url="http://localhost:4100/shortcut.html",
            screenshot_b64=None,
            assignment=assignment,
            shortcut_count_in_session=0,
        )


def test_lookup_override_maps_three_urls():
    assert lookup_override("http://localhost:4100/on-task.html").state == AlignmentState.on_task
    assert lookup_override("http://localhost:4100/drift.html").state == AlignmentState.off_task
    assert lookup_override("http://localhost:4100/shortcut.html").state == AlignmentState.shortcut_seeking
    assert lookup_override("http://example.com/anything.html") is None
    assert lookup_override(None) is None
