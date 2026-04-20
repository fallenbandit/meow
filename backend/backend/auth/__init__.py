"""Authentication helpers for MentorOS backend.

During the alpha demo we ship a fixed bearer-token gate for parent-facing
endpoints (see :mod:`backend.auth.demo`). Production auth is deferred; callers
hitting parent routes without demo_mode will receive a 501.
"""

from backend.auth.demo import require_parent

__all__ = ["require_parent"]
