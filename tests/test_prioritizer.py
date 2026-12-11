
import sys
from pathlib import Path
from datetime import datetime, timedelta, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from osii.models import Issue
from osii.prioritizer import (
    calculate_priority,
    get_priority_level,
    prioritize_issues,
)


def make_issue(**kwargs):
    defaults = {
        "id": 1,
        "number": 1,
        "title": "Test issue",
        "body": "",
        "state": "open",
        "html_url": "https://github.com/example/repo/issues/1",
        "author": "test-user",
    }
    defaults.update(kwargs)
    return Issue(**defaults)


def test_calculate_priority_for_basic_issue():
    issue = make_issue()

    assert calculate_priority(issue) == 0.0


def test_calculate_priority_includes_label_and_category_weights():
    issue = make_issue(
        labels=["high", "bug"],
        category="bug",
    )

    assert calculate_priority(issue) == 60.0


def test_calculate_priority_includes_community_activity():
    issue = make_issue(
        comments=3,
        reactions=4,
    )

    assert calculate_priority(issue) == 10.0


def test_calculate_priority_caps_community_activity():
    issue = make_issue(
        comments=100,
        reactions=100,
    )

    assert calculate_priority(issue) == 20.0


def test_calculate_priority_includes_age_signal():
    issue = make_issue(
        created_at=datetime.now(timezone.utc) - timedelta(days=60)
    )

    assert calculate_priority(issue) == 2.0


def test_calculate_priority_caps_score_at_100():
    issue = make_issue(
        labels=["critical", "bug"],
        category="bug",
        comments=100,
        reactions=100,
        created_at=datetime.now(timezone.utc) - timedelta(days=600),
    )

    assert calculate_priority(issue) == 100.0


def test_priority_level_boundaries():
    assert get_priority_level(0) == "Low"
    assert get_priority_level(19.99) == "Low"
    assert get_priority_level(20) == "Medium"
    assert get_priority_level(44.99) == "Medium"
    assert get_priority_level(45) == "High"
    assert get_priority_level(69.99) == "High"
    assert get_priority_level(70) == "Critical"


def test_prioritize_issues_assigns_scores_and_levels():
    issues = [
        make_issue(number=1),
        make_issue(
            id=2,
            number=2,
            labels=["critical"],
            category="bug",
        ),
    ]

    result = prioritize_issues(issues)

    assert result is issues
    assert issues[0].priority_score == 0.0
    assert issues[0].priority_level == "Low"
    assert issues[1].priority_score == 60.0
    assert issues[1].priority_level == "High"
