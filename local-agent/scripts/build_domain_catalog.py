"""Build a generated domain catalog from curated external category feeds."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import Request, urlopen

USER_AGENT = "MentorOS-DomainCatalog/1.0"
ROOT = Path(__file__).resolve().parents[1]
OUTPUT_PATH = ROOT / "local_agent" / "data" / "domain_catalog.generated.json"


@dataclass(frozen=True)
class SourceSpec:
    name: str
    category: str
    url: str
    format: str


SOURCES: tuple[SourceSpec, ...] = (
    SourceSpec(
        name="stevenblack_social_sinfonietta",
        category="off_task",
        url="https://raw.githubusercontent.com/StevenBlack/hosts/master/extensions/social/sinfonietta/hosts",
        format="hosts",
    ),
    SourceSpec(
        name="stevenblack_gambling_sinfonietta",
        category="off_task",
        url="https://raw.githubusercontent.com/StevenBlack/hosts/master/extensions/gambling/sinfonietta/hosts",
        format="hosts",
    ),
    SourceSpec(
        name="stevenblack_gambling_bigdargon",
        category="off_task",
        url="https://raw.githubusercontent.com/StevenBlack/hosts/master/extensions/gambling/bigdargon/hosts",
        format="hosts",
    ),
    SourceSpec(
        name="itroasters_chat",
        category="off_task",
        url="https://raw.githubusercontent.com/ITRoasters/Web-Filter-Categories/main/Category%20Data/Chat.txt",
        format="domains",
    ),
)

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


def _download_text(url: str) -> str:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=30) as response:  # noqa: S310
        return response.read().decode("utf-8")


def _extract_registrable_domain(host: str) -> str | None:
    host = host.strip().lower().lstrip(".")
    if not host or re.fullmatch(r"[0-9.]+", host):
        return None

    parts = [part for part in host.split(".") if part]
    if len(parts) < 2:
        return None

    if len(parts) >= 3 and ".".join(parts[-2:]) in _MULTI_LABEL_SUFFIXES:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def _parse_hosts(text: str) -> set[str]:
    domains: set[str] = set()
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        host = line.split()[-1]
        registrable = _extract_registrable_domain(host)
        if registrable:
            domains.add(registrable)
    return domains


def _parse_domains(text: str) -> set[str]:
    domains: set[str] = set()
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        registrable = _extract_registrable_domain(line)
        if registrable:
            domains.add(registrable)
    return domains


def build_catalog() -> dict[str, object]:
    categories: dict[str, set[str]] = {}
    source_stats: list[dict[str, object]] = []

    for source in SOURCES:
        text = _download_text(source.url)
        if source.format == "hosts":
            domains = _parse_hosts(text)
        elif source.format == "domains":
            domains = _parse_domains(text)
        else:
            raise ValueError(f"unsupported source format: {source.format}")

        categories.setdefault(source.category, set()).update(domains)
        source_stats.append(
            {
                "name": source.name,
                "category": source.category,
                "url": source.url,
                "format": source.format,
                "domain_count": len(domains),
            }
        )

    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "sources": source_stats,
        "categories": {
            category: sorted(entries) for category, entries in sorted(categories.items())
        },
    }


def main() -> None:
    catalog = build_catalog()
    OUTPUT_PATH.write_text(json.dumps(catalog, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(f"wrote {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
