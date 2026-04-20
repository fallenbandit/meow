"""Tests for the idempotent demo seed module."""

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import Base, async_session_factory, engine
from backend.demo.fixtures import load_assignment
from backend.demo.seed import (
    DEMO_ASSIGNMENT_ID,
    DEMO_CHILD_ID,
    DEMO_PARENT_ID,
    DEMO_SESSION_ID,
    SeedResult,
    seed_demo_state,
)
from backend.models.assignment import Assignment
from backend.models.child import Child
from backend.models.parent import Parent
from backend.models.session import Session


@pytest_asyncio.fixture
async def db() -> AsyncSession:
    """Yield a fresh AsyncSession with a clean schema for each test."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    async with async_session_factory() as session:
        yield session


@pytest.mark.asyncio
async def test_seed_creates_deterministic_rows(db: AsyncSession) -> None:
    result = await seed_demo_state(db)

    assert result == SeedResult(
        parent_id=DEMO_PARENT_ID,
        child_id=DEMO_CHILD_ID,
        assignment_id=DEMO_ASSIGNMENT_ID,
        session_id=DEMO_SESSION_ID,
    )

    parent = await db.get(Parent, DEMO_PARENT_ID)
    child = await db.get(Child, DEMO_CHILD_ID)
    assignment = await db.get(Assignment, DEMO_ASSIGNMENT_ID)
    session = await db.get(Session, DEMO_SESSION_ID)

    assert parent is not None
    assert child is not None and child.parent_id == DEMO_PARENT_ID
    assert assignment is not None
    assert session is not None
    assert session.child_id == DEMO_CHILD_ID
    assert session.assignment_id == DEMO_ASSIGNMENT_ID


@pytest.mark.asyncio
async def test_seed_is_idempotent(db: AsyncSession) -> None:
    """Calling seed twice must not duplicate rows or raise."""
    first = await seed_demo_state(db)
    second = await seed_demo_state(db)

    assert first == second

    for model in (Parent, Child, Assignment, Session):
        rows = (await db.execute(select(model))).scalars().all()
        assert len(rows) == 1, f"{model.__name__} was duplicated: {rows}"


@pytest.mark.asyncio
async def test_seed_uses_geometry_fixture(db: AsyncSession) -> None:
    fixture = load_assignment("geometry_assignment")
    await seed_demo_state(db)

    assignment = await db.get(Assignment, DEMO_ASSIGNMENT_ID)
    assert assignment is not None
    assert assignment.title == fixture["title"]
    assert assignment.subject == fixture["subject"]
    assert assignment.description == fixture["description"]
    assert assignment.allowed_resources == [
        *fixture["aligned_urls"],
        *fixture["drift_urls"],
        *fixture["shortcut_urls"],
    ]
