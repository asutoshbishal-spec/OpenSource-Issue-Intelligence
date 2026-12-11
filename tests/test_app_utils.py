
import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from osii.app_utils import (
    cancel_repository_deletion,
    finish_repository_deletion,
    matches_issue_search,
    parse_datetime,
    request_repository_deletion,
)


def test_parse_datetime_with_iso_string():
    result = parse_datetime("2024-01-15T10:30:00")
    assert result is not None
    assert result.year == 2024
    assert result.month == 1
    assert result.day == 15
    assert result.hour == 10
    assert result.minute == 30


def test_parse_datetime_with_z_suffix():
    result = parse_datetime("2024-01-15T10:30:00Z")
    assert result is not None
    assert result.year == 2024
    assert result.month == 1
    assert result.day == 15


def test_parse_datetime_with_timezone():
    result = parse_datetime("2024-01-15T10:30:00+00:00")
    assert result is not None
    assert result.year == 2024
    assert result.month == 1
    assert result.day == 15


def test_parse_datetime_with_none():
    result = parse_datetime(None)
    assert result is None


def test_parse_datetime_with_empty_string():
    result = parse_datetime("")
    assert result is None


def test_parse_datetime_with_invalid_string():
    result = parse_datetime("invalid-date")
    assert result is None


@pytest.mark.parametrize(
    ("title", "body", "labels", "query"),
    [
        ("Crash on startup", "", "", "CRASH"),
        ("", "The request timeout occurred", "", "TIMEOUT"),
        ("", "", "bug, needs triage", "triage"),
    ],
)
def test_matches_issue_search_across_title_body_and_labels(
    title, body, labels, query
):
    assert matches_issue_search(title, body, labels, query)


def test_matches_issue_search_treats_special_characters_literally():
    assert matches_issue_search(
        "Support for .*+[x]? tokens", "", "", ".*+[x]?"
    )
    assert not matches_issue_search(
        "Support for any tokens", "", "", ".*"
    )


def test_repository_deletion_confirmation_can_be_cancelled():
    analysis = {"repository": "owner/repo", "issues": []}
    state = {
        "delete_confirmation": None,
        "analysis_result": analysis,
    }

    request_repository_deletion(state, "owner/repo")
    assert state["delete_confirmation"] == "owner/repo"

    cancel_repository_deletion(state)
    assert state["delete_confirmation"] is None
    assert state["analysis_result"] is analysis


def test_successful_deletion_clears_matching_analysis_and_confirmation():
    state = {
        "analysis_result": {"repository": "owner/repo", "issues": []},
        "delete_confirmation": "owner/repo",
    }

    finish_repository_deletion(state, "owner/repo", deleted_count=3)

    assert state["analysis_result"] is None
    assert state["delete_confirmation"] is None


def test_deletion_for_another_repository_keeps_current_analysis():
    analysis = {"repository": "owner/current", "issues": []}
    state = {
        "analysis_result": analysis,
        "delete_confirmation": "owner/other",
    }

    finish_repository_deletion(state, "owner/other", deleted_count=3)

    assert state["analysis_result"] is analysis
    assert state["delete_confirmation"] is None
