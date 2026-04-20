"""Demo-mode bearer token dependency for parent-facing endpoints.

The alpha demo gates parent endpoints behind a single hardcoded token so we
can show an authenticated product without shipping a full identity stack.
When ``settings.demo_mode`` is disabled we raise 501 — real auth is a future
concern.
"""

from fastapi import Header, HTTPException

from backend.config import settings


def require_parent(authorization: str | None = Header(default=None)) -> str:
    """FastAPI dependency that validates the demo parent bearer token."""
    if not settings.demo_mode:
        raise HTTPException(status_code=501, detail="Real auth not implemented")
    expected = f"Bearer {settings.demo_parent_token}"
    if authorization != expected:
        raise HTTPException(status_code=401, detail="Invalid token")
    return "demo-parent"
