"""Child list endpoint."""

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_session
from backend.models.child import Child
from backend.schemas.child import ChildResponse

router = APIRouter(tags=["children"])


@router.get("/children", response_model=list[ChildResponse])
async def list_children(db: AsyncSession = Depends(get_session)) -> list[Child]:
    result = await db.execute(select(Child))
    return list(result.scalars().all())
