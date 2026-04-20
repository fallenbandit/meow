"""Main API router — mounts all sub-routers."""

import asyncio

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api import (
    parents,
    children,
    assignments,
    sessions,
    chromebook,
    events,
    approvals,
    summaries,
    seed,
)
from backend.auth import require_parent
from backend.config import settings
from backend.database import get_session
from backend.services import pings

api_router = APIRouter(prefix="/api/v1")

# Parent-facing routes gated behind the demo bearer token. Student-facing
# ingestion (`events`) and infra routes (`seed`, `parents`, `children`,
# `assignments`) stay open for the alpha demo — only approvals/sessions/
# summaries are what the parent PWA hits on behalf of a parent identity.
_parent_dep = [Depends(require_parent)]

api_router.include_router(parents.router)
api_router.include_router(children.router)
api_router.include_router(assignments.router)
api_router.include_router(sessions.router, dependencies=_parent_dep)
api_router.include_router(chromebook.router)
api_router.include_router(events.router)
api_router.include_router(approvals.router, dependencies=_parent_dep)
api_router.include_router(summaries.router, dependencies=_parent_dep)
api_router.include_router(seed.router)


# Top-level, unauthenticated demo health probe. Sibling tooling (demo scripts,
# parent PWA) polls this without a token to decide whether the stack is ready.
health_router = APIRouter(tags=["health"])


@health_router.get("/health")
async def health(db: AsyncSession = Depends(get_session)) -> dict:
    db_ok, (claude_ok, latency_ms) = await asyncio.gather(
        pings.ping_db(db),
        pings.ping_claude_cheap(),
    )

    # ws_ready: the websocket route is registered iff the app is up, so the
    # health endpoint responding at all is the readiness signal we have today.
    ws_ready = True

    # demo_mode may be added to settings by a sibling unit; fall back to demo.
    try:
        demo_mode = bool(settings.demo_mode)  # type: ignore[attr-defined]
    except AttributeError:
        demo_mode = True

    return {
        "db": db_ok,
        "claude": claude_ok,
        "classifier_latency_ms": latency_ms,
        "ws_ready": ws_ready,
        "demo_mode": demo_mode,
    }
