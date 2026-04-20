"""Shared fixtures for local agent tests."""

from __future__ import annotations

import pytest

from local_agent.model_client.schemas import ActivitySnapshot, AssignmentContext


@pytest.fixture
def geometry_assignment() -> AssignmentContext:
    return AssignmentContext(
        title="Pythagorean Theorem Worksheet",
        subject="Geometry",
        description="Complete the worksheet. Show all work.",
        allowed_resources=["khanacademy.org", "calculator"],
        expected_deliverable="Completed worksheet in Google Docs",
    )


@pytest.fixture
def on_task_snapshot() -> ActivitySnapshot:
    return ActivitySnapshot(
        app_name="Google Chrome",
        window_title="Pythagorean Theorem Worksheet - Google Docs",
        url="https://docs.google.com/document/d/abc123",
    )


@pytest.fixture
def off_task_snapshot() -> ActivitySnapshot:
    return ActivitySnapshot(
        app_name="Roblox",
        window_title="Roblox - Adventure Game",
    )


@pytest.fixture
def shortcut_snapshot() -> ActivitySnapshot:
    return ActivitySnapshot(
        app_name="Google Chrome",
        window_title="pythagorean theorem worksheet answers - Google Search",
        url="https://www.google.com/search?q=pythagorean+theorem+worksheet+answers",
    )


@pytest.fixture
def educational_snapshot() -> ActivitySnapshot:
    return ActivitySnapshot(
        app_name="Google Chrome",
        window_title="Pythagorean Theorem | Khan Academy",
        url="https://www.khanacademy.org/math/geometry/pythagorean-theorem",
    )


@pytest.fixture
def answer_farm_snapshot() -> ActivitySnapshot:
    return ActivitySnapshot(
        app_name="Google Chrome",
        window_title="Pythagorean Theorem Solutions - Chegg.com",
        url="https://www.chegg.com/homework-help/pythagorean-theorem",
    )
