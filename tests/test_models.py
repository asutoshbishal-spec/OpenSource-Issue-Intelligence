
import sys
from pathlib import Path
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from osii.models import Issue


def test_issue_creation_with_defaults():
    issue = Issue(
        id=1,
        number=1,
        title="Test issue",
        body="Test body",
        state="open",
        html_url="https://github.com/example/repo/issues/1",
        author="test-user",
    )

    assert issue.id == 1
    assert issue.number == 1
    assert issue.title == "Test issue"
    assert issue.body == "Test body"
    assert issue.state == "open"
    assert issue.html_url == "https://github.com/example/repo/issues/1"
    assert issue.author == "test-user"
    assert issue.labels == []
    assert issue.comments == 0
    assert issue.reactions == 0
    assert issue.created_at is None
    assert issue.updated_at is None
    assert issue.category == "other"
    assert issue.priority_score == 0
    assert issue.priority_level == "Low"


def test_issue_creation_with_all_fields():
    created = datetime(2024, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
    updated = datetime(2024, 1, 2, 12, 0, 0, tzinfo=timezone.utc)

    issue = Issue(
        id=1,
        number=1,
        title="Test issue",
        body="Test body",
        state="open",
        html_url="https://github.com/example/repo/issues/1",
        author="test-user",
        labels=["bug", "high-priority"],
        comments=5,
        reactions=3,
        created_at=created,
        updated_at=updated,
        category="bug",
        priority_score=75.5,
        priority_level="Critical",
    )

    assert issue.labels == ["bug", "high-priority"]
    assert issue.comments == 5
    assert issue.reactions == 3
    assert issue.created_at == created
    assert issue.updated_at == updated
    assert issue.category == "bug"
    assert issue.priority_score == 75.5
    assert issue.priority_level == "Critical"


def test_issue_from_github_minimal_data():
    data = {
        "id": 123,
        "number": 42,
        "title": "Issue title",
        "state": "open",
        "html_url": "https://github.com/owner/repo/issues/42",
        "user": {"login": "contributor"},
    }

    issue = Issue.from_github(data)

    assert issue.id == 123
    assert issue.number == 42
    assert issue.title == "Issue title"
    assert issue.body == ""
    assert issue.state == "open"
    assert issue.html_url == "https://github.com/owner/repo/issues/42"
    assert issue.author == "contributor"
    assert issue.labels == []
    assert issue.comments == 0
    assert issue.reactions == 0


def test_issue_from_github_with_labels():
    data = {
        "id": 123,
        "number": 42,
        "title": "Issue title",
        "state": "open",
        "html_url": "https://github.com/owner/repo/issues/42",
        "user": {"login": "contributor"},
        "labels": [
            {"name": "bug"},
            {"name": "high-priority"},
        ],
    }

    issue = Issue.from_github(data)

    assert issue.labels == ["bug", "high-priority"]


def test_issue_from_github_with_reactions():
    data = {
        "id": 123,
        "number": 42,
        "title": "Issue title",
        "state": "open",
        "html_url": "https://github.com/owner/repo/issues/42",
        "user": {"login": "contributor"},
        "reactions": {
            "url": "https://api.github.com/...",
            "+1": 5,
            "-1": 2,
            "laugh": 3,
        },
    }

    issue = Issue.from_github(data)

    assert issue.reactions == 10  # Sum of individual reaction types excluding url


def test_issue_from_github_with_reactions_total_count():
    data = {
        "id": 123,
        "number": 42,
        "title": "Issue title",
        "state": "open",
        "html_url": "https://github.com/owner/repo/issues/42",
        "user": {"login": "contributor"},
        "reactions": {
            "url": "https://api.github.com/...",
            "total_count": 15,
            "+1": 5,
            "-1": 2,
            "laugh": 3,
        },
    }

    issue = Issue.from_github(data)

    # When total_count is present, use it directly (don't sum individual keys)
    assert issue.reactions == 15


def test_issue_from_github_with_reactions_without_total_count():
    data = {
        "id": 123,
        "number": 42,
        "title": "Issue title",
        "state": "open",
        "html_url": "https://github.com/owner/repo/issues/42",
        "user": {"login": "contributor"},
        "reactions": {
            "url": "https://api.github.com/...",
            "+1": 8,
            "heart": 4,
            "hooray": 2,
        },
    }

    issue = Issue.from_github(data)

    # Sum individual reactions when total_count is absent
    assert issue.reactions == 14


def test_issue_from_github_with_zero_reactions():
    data = {
        "id": 123,
        "number": 42,
        "title": "Issue title",
        "state": "open",
        "html_url": "https://github.com/owner/repo/issues/42",
        "user": {"login": "contributor"},
        "reactions": {
            "url": "https://api.github.com/...",
            "total_count": 0,
        },
    }

    issue = Issue.from_github(data)

    assert issue.reactions == 0


def test_issue_from_github_with_datetime():
    data = {
        "id": 123,
        "number": 42,
        "title": "Issue title",
        "state": "open",
        "html_url": "https://github.com/owner/repo/issues/42",
        "user": {"login": "contributor"},
        "created_at": "2024-01-15T10:30:00Z",
        "updated_at": "2024-01-16T12:00:00Z",
    }

    issue = Issue.from_github(data)

    assert issue.created_at is not None
    assert issue.updated_at is not None
    assert issue.created_at.year == 2024
    assert issue.created_at.month == 1
    assert issue.created_at.day == 15


def test_issue_from_github_handles_missing_user():
    data = {
        "id": 123,
        "number": 42,
        "title": "Issue title",
        "state": "open",
        "html_url": "https://github.com/owner/repo/issues/42",
    }

    issue = Issue.from_github(data)

    assert issue.author == "unknown"


def test_issue_from_github_handles_missing_body():
    data = {
        "id": 123,
        "number": 42,
        "title": "Issue title",
        "state": "open",
        "html_url": "https://github.com/owner/repo/issues/42",
        "user": {"login": "contributor"},
    }

    issue = Issue.from_github(data)

    assert issue.body == ""


def test_issue_from_github_handles_missing_reactions():
    data = {
        "id": 123,
        "number": 42,
        "title": "Issue title",
        "state": "open",
        "html_url": "https://github.com/owner/repo/issues/42",
        "user": {"login": "contributor"},
    }

    issue = Issue.from_github(data)

    assert issue.reactions == 0


def test_searchable_text():
    issue = Issue(
        id=1,
        number=1,
        title="Application crash",
        body="The application crashes on startup with error code 500",
        state="open",
        html_url="https://github.com/example/repo/issues/1",
        author="test-user",
    )

    text = issue.searchable_text()
    assert "Application crash" in text
    assert "The application crashes on startup with error code 500" in text
