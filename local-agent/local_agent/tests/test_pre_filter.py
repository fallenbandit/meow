"""Tests for the pre-filter stage."""

from local_agent.model_client.schemas import ActivitySnapshot, AlignmentState, AssignmentContext
from local_agent.pipeline.pre_filter import check


def _assignment() -> AssignmentContext:
    return AssignmentContext(
        title="Pythagorean Theorem Worksheet",
        subject="Geometry",
        allowed_resources=["khanacademy.org"],
    )


def test_off_task_app() -> None:
    snap = ActivitySnapshot(app_name="Roblox", window_title="Roblox Game")
    result = check(snap, _assignment())
    assert result.is_definitive
    assert result.result is not None
    assert result.result.state == AlignmentState.off_task


def test_shortcut_keyword_in_title() -> None:
    snap = ActivitySnapshot(
        app_name="Google Chrome",
        window_title="what is the answer to pythagorean theorem",
    )
    result = check(snap, _assignment())
    assert result.is_definitive
    assert result.result is not None
    assert result.result.state == AlignmentState.shortcut_seeking


def test_answer_farm_domain() -> None:
    snap = ActivitySnapshot(
        app_name="Google Chrome",
        window_title="Chegg Solutions",
        url="https://www.chegg.com/answers",
    )
    result = check(snap, _assignment())
    assert result.is_definitive
    assert result.result is not None
    assert result.result.state == AlignmentState.shortcut_seeking


def test_on_task_productivity_app() -> None:
    snap = ActivitySnapshot(
        app_name="Google Docs",
        window_title="Pythagorean Theorem Worksheet",
    )
    result = check(snap, _assignment())
    assert result.is_definitive
    assert result.result is not None
    assert result.result.state == AlignmentState.on_task


def test_reference_app() -> None:
    snap = ActivitySnapshot(app_name="Calculator", window_title="Calculator")
    result = check(snap, _assignment())
    assert result.is_definitive
    assert result.result is not None
    assert result.result.state == AlignmentState.plausibly_related


def test_ambiguous_defers_to_model() -> None:
    snap = ActivitySnapshot(
        app_name="Google Chrome",
        window_title="Some random page",
        url="https://example.com/page",
    )
    result = check(snap, _assignment())
    assert not result.is_definitive


def test_browser_on_educational_domain_with_title_match() -> None:
    """Browser + allowed educational domain + title matches assignment → on_task."""
    snap = ActivitySnapshot(
        app_name="Google Chrome",
        window_title="Pythagorean Theorem | Khan Academy",
        url="https://www.khanacademy.org/math/geometry/pythagorean-theorem",
    )
    result = check(snap, _assignment())
    assert result.is_definitive
    assert result.result is not None
    assert result.result.state == AlignmentState.on_task


def test_browser_on_educational_domain_without_title_match() -> None:
    """Browser + educational domain but unrelated title → defer to model."""
    snap = ActivitySnapshot(
        app_name="Google Chrome",
        window_title="Biology Cell Structure | Khan Academy",
        url="https://www.khanacademy.org/science/biology",
    )
    result = check(snap, _assignment())
    assert not result.is_definitive
