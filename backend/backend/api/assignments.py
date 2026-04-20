"""Assignment CRUD endpoints."""

import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_session
from backend.models.assignment import Assignment
from backend.schemas.assignment import AssignmentCreate, AssignmentResponse

logger = logging.getLogger(__name__)
router = APIRouter(tags=["assignments"])


@router.post("/assignments", response_model=AssignmentResponse, status_code=201)
async def create_assignment(
    body: AssignmentCreate,
    db: AsyncSession = Depends(get_session),
) -> Assignment:
    assignment = Assignment(
        title=body.title,
        subject=body.subject,
        description=body.description,
        allowed_resources=body.allowed_resources,
        due_date=body.due_date,
        source_type=body.source_type,
    )
    db.add(assignment)
    await db.commit()
    await db.refresh(assignment)
    logger.info("Created assignment %s", assignment.id)
    return assignment


@router.get("/assignments", response_model=list[AssignmentResponse])
async def list_assignments(
    db: AsyncSession = Depends(get_session),
) -> list[Assignment]:
    result = await db.execute(select(Assignment).order_by(Assignment.created_at.desc()))
    return list(result.scalars().all())


@router.get("/assignments/{assignment_id}", response_model=AssignmentResponse)
async def get_assignment(
    assignment_id: str,
    db: AsyncSession = Depends(get_session),
) -> Assignment:
    result = await db.execute(select(Assignment).where(Assignment.id == assignment_id))
    assignment = result.scalar_one_or_none()
    if assignment is None:
        raise HTTPException(status_code=404, detail="Assignment not found")
    return assignment
