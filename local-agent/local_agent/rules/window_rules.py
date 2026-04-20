"""Window-title and app-name pattern matching rules."""

from __future__ import annotations

import re

from local_agent.model_client.schemas import AlignmentState

# Apps that are almost certainly off-task during a study session.
_OFF_TASK_APPS: set[str] = {
    "fortnite",
    "roblox",
    "minecraft",
    "steam",
    "epic games launcher",
    "discord",
    "slack",
    "messages",
    "imessage",
    "snapchat",
    "instagram",
    "tiktok",
    "spotify",
    "apple music",
    "netflix",
    "hulu",
}

# Apps that are typically on-task when they match the assignment deliverable.
_PRODUCTIVITY_APPS: set[str] = {
    "google docs",
    "google sheets",
    "google slides",
    "microsoft word",
    "microsoft excel",
    "microsoft powerpoint",
    "pages",
    "numbers",
    "keynote",
    "notion",
    "overleaf",
}

# Apps that are plausibly related (reference / utility).
_REFERENCE_APPS: set[str] = {
    "calculator",
    "grapher",
    "preview",
    "dictionary",
    "books",
}

# Browser app names — need deeper URL/title inspection.
_BROWSER_APPS: set[str] = {
    "google chrome",
    "safari",
    "firefox",
    "microsoft edge",
    "brave browser",
    "arc",
    "opera",
    "vivaldi",
}

_ASSIGNMENT_KW = re.compile(
    r"(essay|report|worksheet|lab|assignment|homework|project|presentation)",
    re.IGNORECASE,
)


def classify_app(app_name: str) -> AlignmentState | None:
    """Classify by app name alone.  Returns None when the app is a browser
    (needs URL/title inspection) or otherwise ambiguous."""
    name = app_name.strip().lower()

    if name in _OFF_TASK_APPS:
        return AlignmentState.off_task
    if name in _PRODUCTIVITY_APPS:
        return AlignmentState.on_task
    if name in _REFERENCE_APPS:
        return AlignmentState.plausibly_related
    if name in _BROWSER_APPS:
        return None  # needs further inspection

    return None  # unknown app — pass to next stage


def title_matches_assignment(window_title: str, assignment_title: str) -> bool:
    """Heuristic: does the window title look like it relates to the assignment?"""
    title_lower = window_title.lower()
    # Check if any significant word from the assignment title appears.
    words = [w for w in assignment_title.lower().split() if len(w) > 3]
    return any(w in title_lower for w in words)


def title_looks_like_deliverable(window_title: str) -> bool:
    """Return True if the window title suggests the student is editing a deliverable."""
    return bool(_ASSIGNMENT_KW.search(window_title))
