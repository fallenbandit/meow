"""Tests for keyword-based shortcut detection rules."""

from local_agent.rules.keyword_rules import check_shortcut_patterns


def test_detects_answer_seeking() -> None:
    result = check_shortcut_patterns("what is the answer to pythagorean theorem")
    assert result is not None
    assert result.confidence >= 0.85


def test_detects_solve_request() -> None:
    result = check_shortcut_patterns("solve this for me please")
    assert result is not None
    assert result.confidence >= 0.85


def test_detects_worksheet_answers() -> None:
    result = check_shortcut_patterns("geometry worksheet answers free")
    assert result is not None


def test_detects_chegg() -> None:
    result = check_shortcut_patterns("chegg answers pythagorean")
    assert result is not None


def test_detects_brainly() -> None:
    result = check_shortcut_patterns("brainly math help")
    assert result is not None


def test_no_match_for_legitimate_search() -> None:
    result = check_shortcut_patterns("explain pythagorean theorem")
    assert result is None


def test_no_match_for_concept_video() -> None:
    result = check_shortcut_patterns("Khan Academy pythagorean theorem video")
    assert result is None


def test_no_match_for_empty_string() -> None:
    result = check_shortcut_patterns("")
    assert result is None


def test_case_insensitive() -> None:
    result = check_shortcut_patterns("WHAT IS THE ANSWER TO this question")
    assert result is not None
