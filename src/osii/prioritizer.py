
from datetime import datetime, timezone

from .models import Issue


def calculate_priority(issue: Issue) -> float:
    """Calculate an explainable priority score between 0 and 100."""

    score = 0.0
    labels = {label.lower() for label in issue.labels}

    # Label-based signals
    if labels & {"critical", "blocker", "p0"}:
        score += 45
    elif labels & {"high", "priority: high", "p1"}:
        score += 30
    elif labels & {"medium", "priority: medium", "p2"}:
        score += 15

    if "bug" in labels:
        score += 15

    # Category-based signals
    category_weights = {
        "bug": 15,
        "feature": 8,
        "documentation": 4,
        "question": 3,
        "other": 0,
    }
    score += category_weights.get(issue.category, 0)

    # Community activity
    score += min(issue.comments * 2, 10)
    score += min(issue.reactions, 10)

    # Age signal: older unresolved issues receive a modest increase
    if issue.created_at:
        now = datetime.now(timezone.utc)
        created = issue.created_at

        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)

        age_days = max((now - created).days, 0)
        score += min(age_days / 30, 10)

    return round(min(score, 100), 2)


def get_priority_level(score: float) -> str:
    if score >= 70:
        return "Critical"
    if score >= 45:
        return "High"
    if score >= 20:
        return "Medium"
    return "Low"


def prioritize_issues(issues: list[Issue]) -> list[Issue]:
    """Calculate and assign priority scores to issues."""
    for issue in issues:
        issue.priority_score = calculate_priority(issue)
        issue.priority_level = get_priority_level(issue.priority_score)

    return issues
