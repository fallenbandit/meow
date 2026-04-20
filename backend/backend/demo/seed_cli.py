"""CLI entrypoint: `python -m backend.demo.seed_cli`.

Opens a DB session using the configured engine, runs the demo seed, and prints
the resulting IDs. Safe to run repeatedly.
"""

import asyncio
import json
import sys
from dataclasses import asdict

from backend.database import async_session_factory, engine
from backend.demo.seed import seed_demo_state


async def _main() -> int:
    try:
        async with async_session_factory() as db:
            result = await seed_demo_state(db)
        print(json.dumps(asdict(result), indent=2))
        return 0
    finally:
        await engine.dispose()


if __name__ == "__main__":
    sys.exit(asyncio.run(_main()))
