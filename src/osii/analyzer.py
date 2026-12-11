
from collections import Counter
from typing import Any

from .github_client import GitHubClient
from .models import Issue
from .classifier import classify_issues
from .prioritizer import prioritize_issues
from .duplicate_detector import find_duplicate_candidates
from .storage import IssueStorage


class IssueAnalyzer:
    def __init__(self, storage: IssueStorage | None = None):
        self.github = GitHubClient()
        self.storage = storage or IssueStorage()

    def analyze_repository(
        self,
        repo_input: str,
        max_pages: int = 5,
    ) -> dict:
        """Fetch, analyze, and persist repository issues."""

        owner, repo = self.github.parse_repository(repo_input)
        repository = f"{owner}/{repo}"

        raw_issues, is_complete_fetch = self.github.fetch_open_issues(
            repository,
            max_pages=max_pages,
        )

        issues = [
            Issue.from_github(item)
            for item in raw_issues
        ]

        classify_issues(issues)
        prioritize_issues(issues)

        duplicates = find_duplicate_candidates(issues)

        saved_count = self.storage.save_issues(
            repository,
            issues,
            is_complete_fetch=is_complete_fetch,
        )

        return {
            "repository": repository,
            "issues": issues,
            "duplicates": duplicates,
            "total_issues": len(issues),
            "saved_count": saved_count,
            "insights": self._generate_insights(issues),
        }

    def _generate_insights(self, issues: list[Issue]) -> dict[str, Any]:
        """Generate repository-level insights from analyzed issues."""
        if not issues:
            return {
                "category_distribution": {},
                "priority_distribution": {},
                "top_contributors": [],
                "avg_comments": 0.0,
                "avg_reactions": 0.0,
            }

        category_counts = Counter(issue.category for issue in issues)
        priority_counts = Counter(issue.priority_level for issue in issues)

        author_issue_counts = Counter(issue.author for issue in issues)
        # Only include top contributors if there are meaningful contributors
        # (at least one contributor with more than 1 issue, or fewer than 20 unique authors)
        top_contributors = []
        if author_issue_counts:
            max_count = max(author_issue_counts.values())
            if max_count > 1 or len(author_issue_counts) < 20:
                top_contributors = [
                    {"author": author, "issue_count": count}
                    for author, count in author_issue_counts.most_common(5)
                ]

        total_comments = sum(issue.comments for issue in issues)
        total_reactions = sum(issue.reactions for issue in issues)

        return {
            "category_distribution": dict(category_counts),
            "priority_distribution": dict(priority_counts),
            "top_contributors": top_contributors,
            "avg_comments": round(total_comments / len(issues), 2),
            "avg_reactions": round(total_reactions / len(issues), 2),
        }
