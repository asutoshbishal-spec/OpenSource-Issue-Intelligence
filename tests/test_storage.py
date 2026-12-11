
import sys
from pathlib import Path
from datetime import datetime, timezone
import sqlite3
import tempfile
import pytest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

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


def test_storage_creates_database_and_table():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = IssueStorage(db_path)

        assert db_path.exists()
        assert storage.db_path == db_path


def test_save_and_load_issues():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = IssueStorage(db_path)

        issues = [
            make_issue(
                id=1,
                number=1,
                title="First issue",
                labels=["bug"],
                category="bug",
                priority_score=50.0,
                priority_level="High",
            ),
            make_issue(
                id=2,
                number=2,
                title="Second issue",
                labels=["feature"],
                category="feature",
                priority_score=30.0,
                priority_level="Medium",
            ),
        ]

        saved_count = storage.save_issues("owner/repo", issues)
        assert saved_count == 2

        loaded = storage.load_issues("owner/repo")
        assert len(loaded) == 2
        # Issues are returned in descending order by number
        assert loaded[0]["title"] == "Second issue"
        assert loaded[0]["labels"] == ["feature"]
        assert loaded[0]["category"] == "feature"
        assert loaded[0]["priority_score"] == 30.0
        assert loaded[0]["priority_level"] == "Medium"
        assert loaded[1]["title"] == "First issue"
        assert loaded[1]["labels"] == ["bug"]
        assert loaded[1]["category"] == "bug"
        assert loaded[1]["priority_score"] == 50.0
        assert loaded[1]["priority_level"] == "High"


def test_save_issues_upserts_on_conflict():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = IssueStorage(db_path)

        issues = [
            make_issue(
                id=1,
                number=1,
                title="Original title",
                comments=5,
            ),
        ]

        storage.save_issues("owner/repo", issues)

        # Update the same issue
        updated_issues = [
            make_issue(
                id=1,
                number=1,
                title="Updated title",
                comments=10,
            ),
        ]

        saved_count = storage.save_issues("owner/repo", updated_issues)
        assert saved_count == 1

        loaded = storage.load_issues("owner/repo")
        assert len(loaded) == 1
        assert loaded[0]["title"] == "Updated title"
        assert loaded[0]["comments"] == 10


def test_load_issues_returns_empty_for_nonexistent_repo():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = IssueStorage(db_path)

        loaded = storage.load_issues("nonexistent/repo")
        assert loaded == []


def test_delete_repository():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = IssueStorage(db_path)

        issues = [make_issue(id=1, number=1, title="Test")]
        storage.save_issues("owner/repo", issues)

        deleted = storage.delete_repository("owner/repo")
        assert deleted == 1

        loaded = storage.load_issues("owner/repo")
        assert loaded == []


def test_delete_repository_returns_zero_for_nonexistent():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = IssueStorage(db_path)

        deleted = storage.delete_repository("nonexistent/repo")
        assert deleted == 0


def test_list_repositories():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = IssueStorage(db_path)

        storage.save_issues("owner/repo1", [make_issue(id=1, number=1)])
        storage.save_issues("owner/repo2", [make_issue(id=2, number=2)])

        repos = storage.list_repositories()
        assert len(repos) == 2
        assert "owner/repo1" in repos
        assert "owner/repo2" in repos


def test_list_repositories_returns_empty_when_none_saved():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = IssueStorage(db_path)

        repos = storage.list_repositories()
        assert repos == []


def test_get_repository_stats():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = IssueStorage(db_path)

        issues = [
            make_issue(
                id=1,
                number=1,
                priority_level="Critical",
                priority_score=80.0,
                comments=5,
                reactions=3,
            ),
            make_issue(
                id=2,
                number=2,
                priority_level="High",
                priority_score=50.0,
                comments=2,
                reactions=1,
            ),
            make_issue(
                id=3,
                number=3,
                priority_level="Low",
                priority_score=10.0,
                comments=0,
                reactions=0,
            ),
        ]

        storage.save_issues("owner/repo", issues)

        stats = storage.get_repository_stats("owner/repo")

        assert stats["total"] == 3
        assert stats["critical"] == 1
        assert stats["high"] == 1
        assert stats["medium"] == 0
        assert stats["low"] == 1
        assert stats["avg_priority"] == pytest.approx(46.67, rel=0.01)
        assert stats["total_comments"] == 7
        assert stats["total_reactions"] == 4


def test_get_repository_stats_for_nonexistent_repo():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = IssueStorage(db_path)

        stats = storage.get_repository_stats("nonexistent/repo")

        assert stats["total"] == 0
        assert stats["critical"] == 0
        assert stats["high"] == 0
        assert stats["medium"] == 0
        assert stats["low"] == 0
        assert stats["avg_priority"] == 0.0
        assert stats["total_comments"] == 0
        assert stats["total_reactions"] == 0


def test_save_issues_with_complete_fetch_reconciles_obsolete(monkeypatch):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = IssueStorage(db_path)

        # Initial save with 3 issues
        initial_issues = [
            make_issue(id=1, number=1, title="Issue 1"),
            make_issue(id=2, number=2, title="Issue 2"),
            make_issue(id=3, number=3, title="Issue 3"),
        ]
        storage.save_issues("owner/repo", initial_issues, is_complete_fetch=True)

        # Save with only 2 issues (issue 3 should be deleted)
        updated_issues = [
            make_issue(id=1, number=1, title="Updated Issue 1"),
            make_issue(id=2, number=2, title="Updated Issue 2"),
        ]
        storage.save_issues("owner/repo", updated_issues, is_complete_fetch=True)

        loaded = storage.load_issues("owner/repo")
        assert len(loaded) == 2
        assert {item["id"] for item in loaded} == {1, 2}


def test_save_issues_with_partial_fetch_preserves_obsolete(monkeypatch):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = IssueStorage(db_path)

        # Initial save with 3 issues
        initial_issues = [
            make_issue(id=1, number=1, title="Issue 1"),
            make_issue(id=2, number=2, title="Issue 2"),
            make_issue(id=3, number=3, title="Issue 3"),
        ]
        storage.save_issues("owner/repo", initial_issues, is_complete_fetch=True)

        # Save with only 2 issues but mark as partial fetch (issue 3 should be preserved)
        partial_issues = [
            make_issue(id=1, number=1, title="Updated Issue 1"),
            make_issue(id=2, number=2, title="Updated Issue 2"),
        ]
        storage.save_issues("owner/repo", partial_issues, is_complete_fetch=False)

        loaded = storage.load_issues("owner/repo")
        assert len(loaded) == 3  # All 3 should still be there
        assert {item["id"] for item in loaded} == {1, 2, 3}


def test_save_issues_complete_fetch_preserves_unrelated_repos():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = IssueStorage(db_path)

        # Save issues for repo1
        repo1_issues = [
            make_issue(id=1, number=1, title="Repo1 Issue 1"),
            make_issue(id=2, number=2, title="Repo1 Issue 2"),
        ]
        storage.save_issues("owner/repo1", repo1_issues, is_complete_fetch=True)

        # Save issues for repo2
        repo2_issues = [
            make_issue(id=3, number=1, title="Repo2 Issue 1"),
        ]
        storage.save_issues("owner/repo2", repo2_issues, is_complete_fetch=True)

        # Update repo1 with fewer issues
        updated_repo1 = [
            make_issue(id=1, number=1, title="Updated Repo1 Issue 1"),
        ]
        storage.save_issues("owner/repo1", updated_repo1, is_complete_fetch=True)

        # repo1 should have 1 issue, repo2 should still have 1
        assert len(storage.load_issues("owner/repo1")) == 1
        assert len(storage.load_issues("owner/repo2")) == 1


def test_save_issues_empty_list_with_complete_fetch_deletes_all():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = IssueStorage(db_path)

        # Initial save with issues
        initial_issues = [
            make_issue(id=1, number=1, title="Issue 1"),
            make_issue(id=2, number=2, title="Issue 2"),
        ]
        storage.save_issues("owner/repo", initial_issues, is_complete_fetch=True)

        # Save empty list with complete fetch (should delete all)
        storage.save_issues("owner/repo", [], is_complete_fetch=True)

        loaded = storage.load_issues("owner/repo")
        assert len(loaded) == 0


def test_save_issues_empty_list_with_partial_fetch_preserves():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = IssueStorage(db_path)

        # Initial save with issues
        initial_issues = [
            make_issue(id=1, number=1, title="Issue 1"),
            make_issue(id=2, number=2, title="Issue 2"),
        ]
        storage.save_issues("owner/repo", initial_issues, is_complete_fetch=True)

        # Save empty list with partial fetch (should preserve)
        storage.save_issues("owner/repo", [], is_complete_fetch=False)

        loaded = storage.load_issues("owner/repo")
        assert len(loaded) == 2


def test_complete_snapshot_failure_rolls_back_upserts_and_deletions(
    monkeypatch,
):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmpdir:
        db_path = Path(tmpdir) / "test.db"
        storage = IssueStorage(db_path)
        storage.save_issues(
            "owner/repo",
            [
                make_issue(id=1, number=1, title="Original title"),
                make_issue(id=2, number=2, title="Obsolete issue"),
            ],
            is_complete_fetch=True,
        )

        real_connect = sqlite3.connect

        class FailOnCommitConnection(sqlite3.Connection):
            delete_executed = False

            def execute(self, sql, parameters=()):
                if sql.lstrip().upper().startswith("DELETE FROM ISSUES"):
                    result = super().execute(sql, parameters)
                    type(self).delete_executed = True
                    return result
                return super().execute(sql, parameters)

            def commit(self):
                raise sqlite3.OperationalError(
                    "simulated commit failure"
                )

        monkeypatch.setattr(
            "osii.storage.sqlite3.connect",
            lambda database, *args, **kwargs: real_connect(
                database,
                *args,
                factory=FailOnCommitConnection,
                **kwargs,
            ),
        )

        with pytest.raises(
            sqlite3.OperationalError,
            match="simulated commit failure",
        ):
            storage.save_issues(
                "owner/repo",
                [make_issue(id=1, number=1, title="Updated title")],
                is_complete_fetch=True,
            )

        assert FailOnCommitConnection.delete_executed is True
        loaded = storage.load_issues("owner/repo")
        by_id = {issue["id"]: issue for issue in loaded}
        assert set(by_id) == {1, 2}
        assert by_id[1]["title"] == "Original title"
        assert by_id[2]["title"] == "Obsolete issue"
