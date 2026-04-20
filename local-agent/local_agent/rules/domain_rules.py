"""Known-domain classification rules."""

from __future__ import annotations

import json
from enum import Enum
from functools import lru_cache
from importlib import resources
from urllib.parse import urlparse


class DomainCategory(str, Enum):
    educational = "educational"
    answer_farm = "answer_farm"
    off_task = "off_task"
    unknown = "unknown"


def _load_generated_category_map() -> dict[str, frozenset[str]]:
    package = resources.files("local_agent.data")
    raw = package.joinpath("domain_catalog.generated.json").read_text(encoding="utf-8")
    payload = json.loads(raw)
    categories = payload.get("categories", {})
    return {
        name: frozenset(entries)
        for name, entries in categories.items()
        if isinstance(entries, list)
    }


@lru_cache(maxsize=1)
def _generated_category_map() -> dict[str, frozenset[str]]:
    return _load_generated_category_map()


# Curated domains that are generally safe for study sessions.
CURATED_EDUCATIONAL_DOMAINS: frozenset[str] = frozenset({
    "khanacademy.org",
    "wikipedia.org",
    "wolframalpha.com",
    "desmos.com",
    "purplemath.com",
    "mathsisfun.com",
    "scholar.google.com",
    "docs.google.com",
    "drive.google.com",
    "classroom.google.com",
    "quizlet.com",  # educational by default; answer-seeking is keyword-based
})

# Curated domains where students typically seek direct answers.
CURATED_ANSWER_FARM_DOMAINS: frozenset[str] = frozenset({
    "brainly.com",
    "chegg.com",
    "coursehero.com",
    "bartleby.com",
    "slader.com",
    "numerade.com",
    "mathway.com",
    "photomath.com",
    "symbolab.com",
    "studocu.com",
})

# Curated domains that are clearly off-task during a study session.
CURATED_OFF_TASK_DOMAINS: frozenset[str] = frozenset({
    "youtube.com",  # default off-task; can be overridden per assignment
    "netflix.com",
    "hulu.com",
    "disneyplus.com",
    "roblox.com",
    "steampowered.com",
    "epicgames.com",
    "coolmathgames.com",
})


def generated_domain_count(category: DomainCategory) -> int:
    """Return the number of generated domains for a given category."""
    return len(_generated_category_map().get(category.value, frozenset()))


# Multi-label public suffixes — when the last two labels form one of these,
# we need to take the last three labels to get the real registered domain.
_MULTI_LABEL_SUFFIXES = frozenset({
    "co.uk",
    "ac.uk",
    "gov.uk",
    "org.uk",
    "com.au",
    "edu.au",
    "gov.au",
    "co.nz",
    "ac.nz",
    "co.jp",
    "ac.jp",
})


def _extract_domain(url: str) -> str:
    """Return the effective registered domain from a URL."""
    if "://" not in url and not url.startswith("//"):
        url = "https://" + url
    hostname = urlparse(url).hostname or ""
    parts = hostname.lower().split(".")
    if len(parts) >= 3:
        last_two = ".".join(parts[-2:])
        if last_two in _MULTI_LABEL_SUFFIXES:
            return ".".join(parts[-3:])
    if len(parts) >= 2:
        return ".".join(parts[-2:])
    return hostname


def _extract_full_hostname(url: str) -> str:
    """Return the full hostname (e.g. 'docs.google.com')."""
    if "://" not in url and not url.startswith("//"):
        url = "https://" + url
    return (urlparse(url).hostname or "").lower()


def classify_domain(
    url: str,
    allowed_domains: list[str] | None = None,
) -> DomainCategory:
    """Classify a URL by its domain."""
    domain = _extract_domain(url)
    full_host = _extract_full_hostname(url)
    if not domain:
        return DomainCategory.unknown

    # Per-assignment overrides take priority.
    if allowed_domains:
        for allowed in allowed_domains:
            allowed_domain = _extract_domain(allowed)
            if (
                domain == allowed_domain
                or full_host.endswith(f".{allowed_domain}")
                or full_host == allowed_domain
            ):
                return DomainCategory.educational

    generated = _generated_category_map()
    answer_farm_domains = CURATED_ANSWER_FARM_DOMAINS | generated.get(
        DomainCategory.answer_farm.value,
        frozenset(),
    )
    off_task_domains = CURATED_OFF_TASK_DOMAINS | generated.get(
        DomainCategory.off_task.value,
        frozenset(),
    )
    educational_domains = CURATED_EDUCATIONAL_DOMAINS | generated.get(
        DomainCategory.educational.value,
        frozenset(),
    )

    if full_host in educational_domains:
        return DomainCategory.educational
    if domain in answer_farm_domains:
        return DomainCategory.answer_farm
    if domain in off_task_domains:
        return DomainCategory.off_task
    if domain in educational_domains:
        return DomainCategory.educational

    return DomainCategory.unknown
