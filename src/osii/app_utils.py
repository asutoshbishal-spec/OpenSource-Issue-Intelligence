from __future__ import annotations

from datetime import datetime
from typing import MutableMapping


def parse_datetime(value: str | None) -> datetime | None:
    """Parse an ISO 8601 datetime, returning None for empty or invalid input."""
    if not value:
        return None

    normalized = f"{value[:-1]}+00:00" if value.endswith("Z") else value
    try:
        return datetime.fromisoformat(normalized)
    except ValueError:
        return None


def matches_issue_search(
    title: str | None,
    body: str | None,
    labels: str | None,
    query: str,
) -> bool:
    """Match a literal, case-insensitive query in title, body, or labels."""
    if not query:
        return True

    needle = query.casefold()
    return any(
        needle in (value or "").casefold()
        for value in (title, body, labels)
    )


def request_repository_deletion(
    session_state: MutableMapping[str, object], repository: str
) -> None:
    """Record the repository for which deletion confirmation is pending."""
    session_state["delete_confirmation"] = repository


def cancel_repository_deletion(
    session_state: MutableMapping[str, object],
) -> None:
    """Clear a pending repository deletion confirmation."""
    session_state["delete_confirmation"] = None


def finish_repository_deletion(
    session_state: MutableMapping[str, object],
    repository: str,
    deleted_count: int,
) -> None:
    """Clear the pending confirmation and any deleted repository analysis."""
    analysis_result = session_state.get("analysis_result")
    if (
        deleted_count > 0
        and isinstance(analysis_result, dict)
        and analysis_result.get("repository") == repository
    ):
        session_state["analysis_result"] = None

    session_state["delete_confirmation"] = None
