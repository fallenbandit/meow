"""Parent and child endpoints."""

import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_session
from backend.models.parent import Parent
from backend.models.child import Child
from backend.schemas.parent import ParentCreate, ParentResponse
from backend.schemas.child import ChildCreate, ChildResponse

logger = logging.getLogger(__name__)
router = APIRouter(tags=["parents"])


@router.post("/parents", response_model=ParentResponse, status_code=201)
async def create_parent(
    body: ParentCreate,
    db: AsyncSession = Depends(get_session),
) -> Parent:
    parent = Parent(name=body.name, email=body.email, device_token=body.device_token)
    db.add(parent)
    await db.commit()
    await db.refresh(parent)
    # Avoid a lazy load from ParentResponse.children during serialization:
    # a fresh parent has no children yet, so populate the collection eagerly.
    parent.children = []
    logger.info("Created parent %s", parent.id)
    return parent


@router.get("/parents/{parent_id}", response_model=ParentResponse)
async def get_parent(
    parent_id: str,
    db: AsyncSession = Depends(get_session),
) -> Parent:
    result = await db.execute(select(Parent).where(Parent.id == parent_id))
    parent = result.scalar_one_or_none()
    if parent is None:
        raise HTTPException(status_code=404, detail="Parent not found")
    return parent


@router.post("/parents/{parent_id}/children", response_model=ChildResponse, status_code=201)
async def add_child(
    parent_id: str,
    body: ChildCreate,
    db: AsyncSession = Depends(get_session),
) -> Child:
    result = await db.execute(select(Parent).where(Parent.id == parent_id))
    if result.scalar_one_or_none() is None:
        raise HTTPException(status_code=404, detail="Parent not found")

    child = Child(name=body.name, grade_band=body.grade_band, parent_id=parent_id)
    db.add(child)
    await db.commit()
    await db.refresh(child)
    logger.info("Created child %s for parent %s", child.id, parent_id)
    return child
