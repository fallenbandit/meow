"""Seed demo data endpoint."""

import logging

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_session
from backend.models.parent import Parent
from backend.models.child import Child
from backend.models.assignment import Assignment

logger = logging.getLogger(__name__)
router = APIRouter(tags=["seed"])

DEMO_PARENT_EMAIL = "demo@mentoros.dev"
DEMO_ASSIGNMENT_TITLE = "Pythagorean Theorem Practice"


@router.post("/seed")
async def seed_demo_data(db: AsyncSession = Depends(get_session)) -> dict:
    """Create demo data: a parent, a child, and a geometry assignment.

    Idempotent — calling this repeatedly returns the existing row IDs rather
    than duplicating demo rows. This lets the demo script be run multiple
    times without bloating the database or breaking uniqueness assumptions.
    """
    existing = (
        await db.execute(select(Parent).where(Parent.email == DEMO_PARENT_EMAIL))
    ).scalar_one_or_none()
    if existing is not None:
        child = (
            await db.execute(select(Child).where(Child.parent_id == existing.id))
        ).scalars().first()
        assignment = (
            await db.execute(
                select(Assignment).where(Assignment.title == DEMO_ASSIGNMENT_TITLE)
            )
        ).scalars().first()
        logger.info("Seed is a no-op; demo data already exists for parent %s", existing.id)
        return {
            "parent_id": existing.id,
            "child_id": child.id if child else None,
            "assignment_id": assignment.id if assignment else None,
            "message": "Demo data already exists",
        }

    parent = Parent(name="Demo Parent", email=DEMO_PARENT_EMAIL)
    db.add(parent)
    await db.flush()

    child = Child(name="Billy", grade_band="6-8", parent_id=parent.id)
    db.add(child)
    await db.flush()

    assignment = Assignment(
        title=DEMO_ASSIGNMENT_TITLE,
        subject="Geometry",
        description=(
            "Complete the worksheet on the Pythagorean Theorem. "
            "Show your work for each problem. Use approved resources only."
        ),
        allowed_resources=[
            "Khan Academy - Pythagorean Theorem",
            "Google Docs - Geometry Worksheet",
        ],
        source_type="manual",
    )
    db.add(assignment)
    await db.commit()

    logger.info(
        "Seeded demo data: parent=%s, child=%s, assignment=%s",
        parent.id,
        child.id,
        assignment.id,
    )
    return {
        "parent_id": parent.id,
        "child_id": child.id,
        "assignment_id": assignment.id,
        "message": "Demo data created successfully",
    }
