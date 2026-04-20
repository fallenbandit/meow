"""Idempotent demo seed module.

`seed_demo_state(db)` creates a deterministic parent/child/assignment/session
set of rows used by the demo. The IDs are fixed strings so downstream demo
tooling (extension, PWA, local agent) can reference them without a discovery
step. Running the seed more than once is a no-op for rows that already exist.
"""

from dataclasses import dataclass

from sqlalchemy.ext.asyncio import AsyncSession

from backend.demo.fixtures import load_assignment
from backend.models.assignment import Assignment
from backend.models.child import Child
from backend.models.parent import Parent
from backend.models.session import Session

DEMO_PARENT_ID = "demo-parent-001"
DEMO_CHILD_ID = "demo-child-001"
DEMO_ASSIGNMENT_ID = "demo-asn-001"
DEMO_SESSION_ID = "demo-sess-001"

DEMO_PARENT_NAME = "Demo Parent"
DEMO_PARENT_EMAIL = "demo-parent@mentoros.dev"
DEMO_CHILD_NAME = "Demo Child"
DEMO_CHILD_GRADE_BAND = "6-8"


@dataclass(frozen=True)
class SeedResult:
    parent_id: str
    child_id: str
    assignment_id: str
    session_id: str


async def _upsert(db: AsyncSession, instance) -> None:
    """Insert `instance` only if its primary key is not already present."""
    model = type(instance)
    existing = await db.get(model, instance.id)
    if existing is None:
        db.add(instance)
        await db.flush()


async def seed_demo_state(db: AsyncSession) -> SeedResult:
    """Create or reuse the fixed demo parent/child/assignment/session set."""
    assignment_fixture = load_assignment("geometry_assignment")

    await _upsert(
        db,
        Parent(id=DEMO_PARENT_ID, name=DEMO_PARENT_NAME, email=DEMO_PARENT_EMAIL),
    )
    await _upsert(
        db,
        Child(
            id=DEMO_CHILD_ID,
            name=DEMO_CHILD_NAME,
            grade_band=DEMO_CHILD_GRADE_BAND,
            parent_id=DEMO_PARENT_ID,
        ),
    )
    await _upsert(
        db,
        Assignment(
            id=DEMO_ASSIGNMENT_ID,
            title=assignment_fixture["title"],
            subject=assignment_fixture["subject"],
            description=assignment_fixture.get("description"),
            allowed_resources=[
                *assignment_fixture.get("aligned_urls", []),
                *assignment_fixture.get("drift_urls", []),
                *assignment_fixture.get("shortcut_urls", []),
            ],
            source_type="demo",
        ),
    )
    await _upsert(
        db,
        Session(
            id=DEMO_SESSION_ID,
            child_id=DEMO_CHILD_ID,
            assignment_id=DEMO_ASSIGNMENT_ID,
            status="active",
        ),
    )

    await db.commit()

    return SeedResult(
        parent_id=DEMO_PARENT_ID,
        child_id=DEMO_CHILD_ID,
        assignment_id=DEMO_ASSIGNMENT_ID,
        session_id=DEMO_SESSION_ID,
    )


__all__ = [
    "DEMO_ASSIGNMENT_ID",
    "DEMO_CHILD_ID",
    "DEMO_PARENT_ID",
    "DEMO_SESSION_ID",
    "SeedResult",
    "seed_demo_state",
]
