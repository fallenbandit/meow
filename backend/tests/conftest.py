"""Shared pytest fixtures for the backend test suite.

Each test runs against a fresh in-memory SQLite database by pointing
`MENTOROS_DATABASE_URL` at a tempfile *before* backend modules are imported,
then rebuilding the schema from `Base.metadata` at session setup.
"""

import os
import tempfile
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
import pytest_asyncio

# Point the backend at a throwaway sqlite file before anything imports
# backend.config / backend.database (which read env at import time).
_TMPDIR = tempfile.mkdtemp(prefix="mentoros-test-")
_DB_PATH = Path(_TMPDIR) / "test.db"
os.environ["MENTOROS_DATABASE_URL"] = f"sqlite+aiosqlite:///{_DB_PATH}"

from httpx import ASGITransport, AsyncClient  # noqa: E402

from backend.database import Base, engine  # noqa: E402
from backend.main import app  # noqa: E402
import backend.models  # noqa: E402,F401 — registers models on Base.metadata


@pytest_asyncio.fixture
async def client() -> AsyncIterator[AsyncClient]:
    """Yield an httpx AsyncClient bound to the FastAPI app with a fresh DB."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture(scope="session", autouse=True)
def _cleanup_tmp_db() -> None:
    """Best-effort removal of the tempdir once the session ends."""
    yield
    try:
        if _DB_PATH.exists():
            _DB_PATH.unlink()
        Path(_TMPDIR).rmdir()
    except OSError:
        pass
