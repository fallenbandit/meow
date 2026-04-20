"""Lightweight health probes for the /health endpoint.

Each probe is intentionally cheap and isolated — the endpoint must stay fast
enough to poll from demo tooling without tripping rate limits or DB load.
"""

from __future__ import annotations

import logging
import os
import time
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

# Cache of (bucket_key, (ok, latency_ms)). Keeping a tiny dict rather than
# functools.lru_cache lets us reset it in tests without poking private state.
_claude_cache: dict[int, tuple[bool, int]] = {}

_CACHE_SECONDS = 30
_CLAUDE_MODEL = "claude-haiku-4-5"


def _time_bucket() -> int:
    """Return a 30-second time bucket used as the claude ping cache key."""
    return int(time.time() / _CACHE_SECONDS)


async def ping_db(session: AsyncSession) -> bool:
    """Return True iff the DB answers a trivial `SELECT 1`."""
    try:
        await session.execute(text("SELECT 1"))
        return True
    except Exception as exc:  # pragma: no cover - defensive
        logger.warning("ping_db failed: %s", exc)
        return False


async def _invoke_claude_cheap() -> tuple[bool, int]:
    """Real network call to claude-haiku-4-5 with a 1-token prompt.

    Factored out so tests can stub it without touching the cache layer.
    """
    api_key = os.environ.get("MENTOROS_ANTHROPIC_API_KEY") or os.environ.get(
        "ANTHROPIC_API_KEY"
    )
    if not api_key:
        return False, 0

    try:
        import anthropic  # type: ignore[import-not-found]
    except ImportError:
        logger.info("anthropic SDK not installed; reporting claude=false")
        return False, 0

    client: Any = anthropic.AsyncAnthropic(api_key=api_key)
    start = time.perf_counter()
    try:
        await client.messages.create(
            model=_CLAUDE_MODEL,
            max_tokens=1,
            messages=[{"role": "user", "content": "ok"}],
        )
    except Exception as exc:
        logger.warning("ping_claude_cheap call failed: %s", exc)
        return False, 0
    elapsed_ms = int((time.perf_counter() - start) * 1000)
    return True, elapsed_ms


async def ping_claude_cheap() -> tuple[bool, int]:
    """Ping the Claude API with a 1-token prompt, cached for 30 seconds.

    Returns (ok, latency_ms). Failures are swallowed and reported as
    (False, 0) so the /health endpoint never propagates exceptions.
    """
    bucket = _time_bucket()
    cached = _claude_cache.get(bucket)
    if cached is not None:
        return cached

    result = await _invoke_claude_cheap()
    # Drop stale buckets so the dict cannot grow unbounded.
    _claude_cache.clear()
    _claude_cache[bucket] = result
    return result
