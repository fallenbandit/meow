"""Demo fixture loader.

Fixtures are plain JSON files co-located with this module. They are read at
call time (no caching) so edits are picked up without restarting the process.
"""

import json
from pathlib import Path

_FIXTURE_DIR = Path(__file__).parent


def load_assignment(name: str) -> dict:
    """Load an assignment fixture by logical name (without extension)."""
    path = _FIXTURE_DIR / f"{name}.json"
    with path.open() as f:
        return json.load(f)


__all__ = ["load_assignment"]
