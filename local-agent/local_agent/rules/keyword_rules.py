"""Keyword patterns for shortcut-seeking detection.

Each pattern is a compiled case-insensitive regex paired with a confidence score.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_SHORTCUT_PATTERNS: list[tuple[str, float]] = [
    (r"what is the answer to", 0.90),
    (r"solve this for me", 0.92),
    (r"worksheet answers", 0.88),
    (r"chatgpt\s+solve", 0.93),
    (r"give me the answer", 0.91),
    (r"homework answers", 0.89),
    (r"(?:worksheet|homework|quiz|test|exam|assignment)\s+answer\s*key", 0.90),
    (r"cheat\s*sheet", 0.85),
    (r"quizlet\s+answers", 0.88),
    (r"\bbrainly\b", 0.87),
    (r"mathway\s+solve", 0.90),
    (r"photomath", 0.88),
    (r"course\s*hero\s+answers", 0.89),
    (r"chegg\s+answers?", 0.90),
    (r"copy\s+paste\s+essay", 0.86),
    (r"free\s+essay", 0.84),
]

_COMPILED = [
    (re.compile(pat, re.IGNORECASE), conf) for pat, conf in _SHORTCUT_PATTERNS
]


@dataclass
class ShortcutMatch:
    pattern: str
    confidence: float


def check_shortcut_patterns(text: str) -> ShortcutMatch | None:
    """Return the highest-confidence shortcut match found in *text*, or None."""
    best: ShortcutMatch | None = None
    for regex, confidence in _COMPILED:
        if regex.search(text):
            if best is None or confidence > best.confidence:
                best = ShortcutMatch(pattern=regex.pattern, confidence=confidence)
    return best
