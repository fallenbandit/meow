"""Tests for domain classification rules."""

from local_agent.rules.domain_rules import (
    DomainCategory,
    _extract_domain,
    classify_domain,
    generated_domain_count,
)


def test_educational_domain() -> None:
    assert classify_domain("https://www.khanacademy.org/math") == DomainCategory.educational


def test_answer_farm_domain() -> None:
    assert classify_domain("https://www.chegg.com/answers") == DomainCategory.answer_farm


def test_off_task_domain() -> None:
    assert classify_domain("https://www.instagram.com/feed") == DomainCategory.off_task


def test_generated_social_domain_is_off_task() -> None:
    assert classify_domain("https://www.facebook.com/feed") == DomainCategory.off_task


def test_generated_gambling_domain_is_off_task() -> None:
    assert classify_domain("https://www.1xbet.com/live") == DomainCategory.off_task


def test_manual_games_domain_is_off_task() -> None:
    assert classify_domain("https://www.coolmathgames.com/0-run-3") == DomainCategory.off_task


def test_unknown_domain() -> None:
    assert classify_domain("https://random-site.example.com") == DomainCategory.unknown


def test_allowed_domain_override() -> None:
    # youtube.com is normally off-task, but can be allowed per assignment
    result = classify_domain(
        "https://www.youtube.com/watch?v=123",
        allowed_domains=["youtube.com"],
    )
    assert result == DomainCategory.educational


def test_google_docs_educational() -> None:
    assert classify_domain("https://docs.google.com/document/d/abc") == DomainCategory.educational


def test_empty_url() -> None:
    assert classify_domain("") == DomainCategory.unknown


def test_brainly_answer_farm() -> None:
    assert classify_domain("https://brainly.com/question/123") == DomainCategory.answer_farm


def test_generated_catalog_has_off_task_entries() -> None:
    assert generated_domain_count(DomainCategory.off_task) > 1000


def test_multi_label_tld_co_uk() -> None:
    """Hosts under multi-label suffixes like .co.uk should use the last 3 labels."""
    assert _extract_domain("https://www.example.co.uk/path") == "example.co.uk"
    assert _extract_domain("https://example.co.uk") == "example.co.uk"


def test_multi_label_tld_com_au() -> None:
    assert _extract_domain("https://foo.bar.com.au/x") == "bar.com.au"


def test_multi_label_tld_allowed_override() -> None:
    """Per-assignment allow-list should work for multi-label TLDs."""
    result = classify_domain(
        "https://www.school.ac.uk/portal",
        allowed_domains=["school.ac.uk"],
    )
    assert result == DomainCategory.educational


def test_single_label_unchanged() -> None:
    """Plain two-label domains still resolve correctly."""
    assert _extract_domain("https://www.khanacademy.org/math") == "khanacademy.org"
