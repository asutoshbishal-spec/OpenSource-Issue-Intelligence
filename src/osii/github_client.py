
import os
import requests
from typing import Any


GITHUB_API_BASE = "https://api.github.com"


class GitHubAPIError(Exception):
    """Raised when the GitHub API request fails."""


class GitHubClient:
    def __init__(self, token: str | None = None):
        self.session = requests.Session()
        self.session.headers.update({
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "OpenSource-Issue-Intelligence",
        })

        token = token or os.getenv("GITHUB_TOKEN")
        if token:
            self.session.headers["Authorization"] = f"Bearer {token}"

    @staticmethod
    def parse_repository(repo_input: str) -> tuple[str, str]:
        """Accept owner/repo or a standard GitHub repository URL."""
        value = repo_input.strip().rstrip("/")

        if value.startswith("https://github.com/"):
            value = value.removeprefix("https://github.com/")

        parts = value.split("/")

        if len(parts) != 2 or not all(parts):
            raise ValueError(
                "Enter a repository as owner/repo or a GitHub URL."
            )

        owner, repo = parts

        if repo.endswith(".git"):
            repo = repo[:-4]

        if not owner or not repo:
            raise ValueError("Invalid GitHub repository.")

        return owner, repo

    def fetch_open_issues(
        self,
        repo_input: str,
        max_pages: int = 5,
        per_page: int = 100,
    ) -> tuple[list[dict[str, Any]], bool]:
        """
        Fetch open issues, excluding pull requests.

        Returns:
            A tuple of (issues, is_complete_fetch) where is_complete_fetch is True
            unless max_pages ended on a full raw GitHub page. A short or empty
            response confirms completion even when it is the final allowed page.
        """
        if not 1 <= max_pages <= 10:
            raise ValueError("max_pages must be between 1 and 10.")

        if not 1 <= per_page <= 100:
            raise ValueError("per_page must be between 1 and 100.")

        owner, repo = self.parse_repository(repo_input)
        url = f"{GITHUB_API_BASE}/repos/{owner}/{repo}/issues"

        issues = []
        is_complete_fetch = True

        for page in range(1, max_pages + 1):
            try:
                response = self.session.get(
                    url,
                    params={
                        "state": "open",
                        "per_page": per_page,
                        "page": page,
                    },
                    timeout=(5, 30),
                )

            except requests.RequestException as exc:
                raise GitHubAPIError(
                    f"Network error while contacting GitHub: {exc}"
                ) from exc

            if response.status_code == 404:
                raise GitHubAPIError(
                    "Repository not found or not publicly accessible."
                )

            if response.status_code == 403:
                remaining = response.headers.get(
                    "X-RateLimit-Remaining", "unknown"
                )
                raise GitHubAPIError(
                    f"GitHub access denied or rate limit exceeded. "
                    f"Remaining requests: {remaining}."
                )

            if response.status_code == 422:
                raise GitHubAPIError(
                    "GitHub rejected the request. Check the repository input."
                )

            if response.status_code >= 500:
                raise GitHubAPIError(
                    f"GitHub server error: HTTP {response.status_code}."
                )

            if not response.ok:
                raise GitHubAPIError(
                    f"GitHub API returned HTTP {response.status_code}."
                )

            try:
                page_data = response.json()
            except ValueError as exc:
                raise GitHubAPIError(
                    "GitHub returned an invalid JSON response."
                ) from exc

            if not isinstance(page_data, list):
                raise GitHubAPIError(
                    "Unexpected response format from GitHub."
                )

            issues.extend(
                item for item in page_data
                if "pull_request" not in item
            )

            if len(page_data) < per_page:
                break
            if page == max_pages:
                # Completeness is based on the raw GitHub response, before PRs
                # are filtered out. A full final page may have more issues.
                is_complete_fetch = False

        return issues, is_complete_fetch
