import re

from .models import Issue

CATEGORY_KEYWORDS = {
    "bug": [
        "bug",
        "error",
        "exception",
        "crash",
        "broken",
        "fails",
        "failure",
        "unexpected",
        "regression",
    ],
    "feature": [
        "feature",
        "enhancement",
        "implement",
        "add support",
        "request",
        "new functionality",
        "improve",
    ],
    "documentation": [
        "documentation",
        "docs",
        "readme",
        "typo",
        "tutorial",
        "guide",
        "example",
    ],
    "question": [
        "question",
        "how to",
        "how do i",
        "help",
        "why does",
        "is it possible",
        "clarification",
    ],
}


def classify_issue(issue: Issue) -> str:
    """Classify an issue using transparent keyword matching."""
    text = issue.searchable_text().lower()

    scores = {}

    for category, keywords in CATEGORY_KEYWORDS.items():
        scores[category] = sum(
            len(re.findall(r"\b" + re.escape(keyword) + r"\b", text))
            for keyword in keywords
        )

    if not any(scores.values()):
        return "other"

    return max(scores, key=scores.get)


def classify_issues(issues: list[Issue]) -> list[Issue]:
    """Assign categories to a collection of issues."""
    for issue in issues:
        issue.category = classify_issue(issue)

    return issues
