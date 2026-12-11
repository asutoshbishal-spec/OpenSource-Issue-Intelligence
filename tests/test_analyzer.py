
import sys
from pathlib import Path
from unittest.mock import Mock, patch
import tempfile
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from osii.analyzer import IssueAnalyzer
from osii.storage import IssueStorage
from osii.models import Issue


def make_issue(**kwargs):
    defaults = {
        "id": 1,
        "number": 1,
        "title": "Test issue",
        "body": "Test body",
        "state": "open",
        "html_url": "https://github.com/example/repo/issues/1",
        "author": "test-user",
    }
    defaults.update(kwargs)
    return Issue(**defaults)


def test_analyzer_initializes_with_default_storage(monkeypatch):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        monkeypatch.setattr(
            "osii.analyzer.IssueStorage",
            lambda: IssueStorage(db_path),
        )

        analyzer = IssueAnalyzer()

        assert analyzer.github is not None
        assert analyzer.storage.db_path == db_path


def test_analyzer_initializes_with_custom_storage():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        custom_storage = IssueStorage(db_path)
        analyzer = IssueAnalyzer(storage=custom_storage)

        assert analyzer.storage is custom_storage


def test_analyze_repository_fetches_and_analyzes_issues(monkeypatch):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = IssueStorage(db_path)
        analyzer = IssueAnalyzer(storage=storage)

        mock_issues_data = [
            {
                "id": 1,
                "number": 1,
                "title": "Application crash",
                "body": "Crashes on startup",
                "state": "open",
                "html_url": "https://github.com/owner/repo/issues/1",
                "user": {"login": "user1"},
                "labels": [{"name": "bug"}],
                "comments": 5,
                "reactions": {"total_count": 2, "url": "x"},
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z",
            },
            {
                "id": 2,
                "number": 2,
                "title": "Add new feature",
                "body": "Please add feature",
                "state": "open",
                "html_url": "https://github.com/owner/repo/issues/2",
                "user": {"login": "user2"},
                "labels": [{"name": "enhancement"}],
                "comments": 3,
                "reactions": {"total_count": 1, "url": "x"},
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z",
            },
        ]

        monkeypatch.setattr(
            analyzer.github,
            "fetch_open_issues",
            Mock(return_value=(mock_issues_data, True))
        )

        result = analyzer.analyze_repository("owner/repo", max_pages=1)

        assert result["repository"] == "owner/repo"
        assert result["total_issues"] == 2
        assert len(result["issues"]) == 2
        assert result["saved_count"] == 2
        assert "duplicates" in result
        assert "insights" in result


def test_analyze_repository_generates_insights(monkeypatch):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = IssueStorage(db_path)
        analyzer = IssueAnalyzer(storage=storage)

        mock_issues_data = [
            {
                "id": 1,
                "number": 1,
                "title": "Bug in code",
                "body": "Error occurs",
                "state": "open",
                "html_url": "https://github.com/owner/repo/issues/1",
                "user": {"login": "user1"},
                "labels": [{"name": "bug"}],
                "comments": 10,
                "reactions": {"total_count": 5, "url": "x"},
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z",
            },
            {
                "id": 2,
                "number": 2,
                "title": "Another bug",
                "body": "Another error",
                "state": "open",
                "html_url": "https://github.com/owner/repo/issues/2",
                "user": {"login": "user1"},
                "labels": [{"name": "bug"}],
                "comments": 2,
                "reactions": {"total_count": 1, "url": "x"},
                "created_at": "2024-01-01T00:00:00Z",
                "updated_at": "2024-01-01T00:00:00Z",
            },
        ]

        monkeypatch.setattr(
            analyzer.github,
            "fetch_open_issues",
            Mock(return_value=(mock_issues_data, True))
        )

        result = analyzer.analyze_repository("owner/repo", max_pages=1)

        insights = result["insights"]
        assert "category_distribution" in insights
        assert "priority_distribution" in insights
        assert "top_contributors" in insights
        assert "avg_comments" in insights
        assert "avg_reactions" in insights

        assert insights["avg_comments"] == 6.0
        assert insights["avg_reactions"] == 3.0
        assert len(insights["top_contributors"]) == 1
        assert insights["top_contributors"][0]["author"] == "user1"
        assert insights["top_contributors"][0]["issue_count"] == 2


def test_generate_insights_with_empty_issues():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = IssueStorage(db_path)
        analyzer = IssueAnalyzer(storage=storage)

        insights = analyzer._generate_insights([])

        assert insights["category_distribution"] == {}
        assert insights["priority_distribution"] == {}
        assert insights["top_contributors"] == []
        assert insights["avg_comments"] == 0.0
        assert insights["avg_reactions"] == 0.0


def test_generate_insights_with_single_issue():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = IssueStorage(db_path)
        analyzer = IssueAnalyzer(storage=storage)

        issue = make_issue(
            id=1,
            number=1,
            title="Test",
            author="test-user",
            comments=5,
            reactions=3,
            category="bug",
            priority_level="High",
        )

        insights = analyzer._generate_insights([issue])

        assert insights["category_distribution"]["bug"] == 1
        assert insights["priority_distribution"]["High"] == 1
        assert insights["avg_comments"] == 5.0
        assert insights["avg_reactions"] == 3.0
        assert len(insights["top_contributors"]) == 1
        assert insights["top_contributors"][0]["author"] == "test-user"
