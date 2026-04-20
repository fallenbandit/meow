"""Integration tests for the classification pipeline with mock mode."""

import pytest

from local_agent.config import AgentConfig
from local_agent.model_client.schemas import ActivitySnapshot, AlignmentState, AssignmentContext
from local_agent.pipeline.classifier import ClassificationPipeline


@pytest.fixture
def mock_pipeline() -> ClassificationPipeline:
    config = AgentConfig(mock_mode=True)
    return ClassificationPipeline(config)


@pytest.fixture
def assignment() -> AssignmentContext:
    return AssignmentContext(
        title="Pythagorean Theorem Worksheet",
        subject="Geometry",
        allowed_resources=["khanacademy.org"],
    )


@pytest.mark.asyncio
async def test_on_task_google_docs(
    mock_pipeline: ClassificationPipeline,
    assignment: AssignmentContext,
) -> None:
    snapshot = ActivitySnapshot(
        app_name="Google Docs",
        window_title="Pythagorean Theorem Worksheet",
        url="https://docs.google.com/document/d/abc",
    )
    result = await mock_pipeline.classify(snapshot, assignment)
    assert result.state == AlignmentState.on_task


@pytest.mark.asyncio
async def test_off_task_game(
    mock_pipeline: ClassificationPipeline,
    assignment: AssignmentContext,
) -> None:
    snapshot = ActivitySnapshot(
        app_name="Roblox",
        window_title="Roblox - Adventure Game",
    )
    result = await mock_pipeline.classify(snapshot, assignment)
    assert result.state == AlignmentState.off_task


@pytest.mark.asyncio
async def test_shortcut_keyword(
    mock_pipeline: ClassificationPipeline,
    assignment: AssignmentContext,
) -> None:
    snapshot = ActivitySnapshot(
        app_name="Google Chrome",
        window_title="what is the answer to pythagorean theorem - Google Search",
    )
    result = await mock_pipeline.classify(snapshot, assignment)
    assert result.state == AlignmentState.shortcut_seeking


@pytest.mark.asyncio
async def test_answer_farm_domain(
    mock_pipeline: ClassificationPipeline,
    assignment: AssignmentContext,
) -> None:
    snapshot = ActivitySnapshot(
        app_name="Google Chrome",
        window_title="Chegg Solutions",
        url="https://www.chegg.com/homework-help/pythagorean",
    )
    result = await mock_pipeline.classify(snapshot, assignment)
    assert result.state == AlignmentState.shortcut_seeking


@pytest.mark.asyncio
async def test_reference_app(
    mock_pipeline: ClassificationPipeline,
    assignment: AssignmentContext,
) -> None:
    snapshot = ActivitySnapshot(
        app_name="Calculator",
        window_title="Calculator",
    )
    result = await mock_pipeline.classify(snapshot, assignment)
    assert result.state == AlignmentState.plausibly_related
