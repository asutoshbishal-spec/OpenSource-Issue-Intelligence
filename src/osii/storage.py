import json
import sqlite3
from pathlib import Path

from .models import Issue

DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "data" / "osii.db"


class IssueStorage:
    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def initialize(self) -> None:
        """Create the issues table if it does not exist."""
        with sqlite3.connect(self.db_path) as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS issues (
                    id INTEGER NOT NULL,
                    repo TEXT NOT NULL,
                    number INTEGER NOT NULL,
                    title TEXT NOT NULL,
                    body TEXT,
                    state TEXT,
                    html_url TEXT,
                    author TEXT,
                    labels TEXT,
                    comments INTEGER DEFAULT 0,
                    reactions INTEGER DEFAULT 0,
                    created_at TEXT,
                    updated_at TEXT,
                    category TEXT,
                    priority_score REAL,
                    priority_level TEXT,
                    PRIMARY KEY (repo, id)
                )
            """)

            connection.execute("""
                CREATE INDEX IF NOT EXISTS idx_issues_repo_number
                ON issues(repo, number)
            """)
        connection.close()

    def save_issues(
        self, repo: str, issues: list[Issue], is_complete_fetch: bool = False
    ) -> int:
        """
        Insert or update analyzed issues for a repository.

        Args:
            repo: Repository identifier (owner/repo)
            issues: List of Issue objects to save
            is_complete_fetch: If True, reconcile obsolete records by deleting
                issues that are no longer in the current snapshot. If False,
                preserve all existing records (partial fetch).

        Returns:
            Number of issues saved
        """
        upsert_query = """
            INSERT INTO issues (
                id, repo, number, title, body, state, html_url,
                author, labels, comments, reactions, created_at,
                updated_at, category, priority_score, priority_level
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(repo, id) DO UPDATE SET
                number = excluded.number,
                title = excluded.title,
                body = excluded.body,
                state = excluded.state,
                html_url = excluded.html_url,
                author = excluded.author,
                labels = excluded.labels,
                comments = excluded.comments,
                reactions = excluded.reactions,
                created_at = excluded.created_at,
                updated_at = excluded.updated_at,
                category = excluded.category,
                priority_score = excluded.priority_score,
                priority_level = excluded.priority_level
        """

        records = [
            (
                issue.id,
                repo,
                issue.number,
                issue.title,
                issue.body,
                issue.state,
                issue.html_url,
                issue.author,
                json.dumps(issue.labels),
                issue.comments,
                issue.reactions,
                issue.created_at.isoformat() if issue.created_at else None,
                issue.updated_at.isoformat() if issue.updated_at else None,
                issue.category,
                issue.priority_score,
                issue.priority_level,
            )
            for issue in issues
        ]

        current_issue_ids = {issue.id for issue in issues}

        with sqlite3.connect(self.db_path) as connection:
            try:
                # Begin transaction
                connection.execute("BEGIN TRANSACTION")

                # Upsert current issues
                if records:
                    connection.executemany(upsert_query, records)

                    # If this is a complete fetch, reconcile obsolete records
                if is_complete_fetch:
                    # Get existing issue IDs for this repository
                    existing_ids = {
                        row[0]
                        for row in connection.execute(
                            "SELECT id FROM issues WHERE repo = ?",
                            (repo,),
                        ).fetchall()
                    }

                    # Find obsolete IDs (existing but not in current snapshot)
                    obsolete_ids = existing_ids - current_issue_ids

                    # Delete obsolete records for this repository only
                    if obsolete_ids:
                        placeholders = ",".join("?" for _ in obsolete_ids)
                        connection.execute(
                            f"DELETE FROM issues WHERE repo = ? AND id IN ({placeholders})",
                            (repo, *obsolete_ids),
                        )
                # Commit transaction
                connection.commit()
            except Exception:
                # Rollback on any error
                connection.rollback()
                raise

        return len(records)

    def load_issues(self, repo: str) -> list[dict]:
        """Load saved issues for a repository."""
        with sqlite3.connect(self.db_path) as connection:
            connection.row_factory = sqlite3.Row

            rows = connection.execute(
                "SELECT * FROM issues WHERE repo = ? ORDER BY number DESC",
                (repo,),
            ).fetchall()

        results = []

        for row in rows:
            item = dict(row)
            item["labels"] = json.loads(item["labels"] or "[]")
            results.append(item)

        return results

    def delete_repository(self, repo: str) -> int:
        """Delete saved issues for one repository."""
        with sqlite3.connect(self.db_path) as connection:
            cursor = connection.execute(
                "DELETE FROM issues WHERE repo = ?",
                (repo,),
            )

        return cursor.rowcount

    def list_repositories(self) -> list[str]:
        """List all repositories with saved issues."""
        with sqlite3.connect(self.db_path) as connection:
            rows = connection.execute(
                "SELECT DISTINCT repo FROM issues ORDER BY repo"
            ).fetchall()

        return [row[0] for row in rows]

    def get_repository_stats(self, repo: str) -> dict:
        """Get summary statistics for a repository."""
        with sqlite3.connect(self.db_path) as connection:
            connection.row_factory = sqlite3.Row

            row = connection.execute(
                """
                SELECT
                    COUNT(*) as total,
                    SUM(CASE WHEN priority_level = 'Critical' THEN 1 ELSE 0 END) as critical,
                    SUM(CASE WHEN priority_level = 'High' THEN 1 ELSE 0 END) as high,
                    SUM(CASE WHEN priority_level = 'Medium' THEN 1 ELSE 0 END) as medium,
                    SUM(CASE WHEN priority_level = 'Low' THEN 1 ELSE 0 END) as low,
                    AVG(priority_score) as avg_priority,
                    SUM(comments) as total_comments,
                    SUM(reactions) as total_reactions
                FROM issues
                WHERE repo = ?
                """,
                (repo,),
            ).fetchone()

        if not row or row["total"] == 0:
            return {
                "total": 0,
                "critical": 0,
                "high": 0,
                "medium": 0,
                "low": 0,
                "avg_priority": 0.0,
                "total_comments": 0,
                "total_reactions": 0,
            }

        return {
            "total": row["total"],
            "critical": row["critical"] or 0,
            "high": row["high"] or 0,
            "medium": row["medium"] or 0,
            "low": row["low"] or 0,
            "avg_priority": round(row["avg_priority"] or 0, 2),
            "total_comments": row["total_comments"] or 0,
            "total_reactions": row["total_reactions"] or 0,
        }
