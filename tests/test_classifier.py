
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from osii.classifier import classify_issue, classify_issues
from osii.models import Issue


def make_issue(title, body=""):
    return Issue(
        id=1,
        number=1,
        title=title,
        body=body,
        state="open",
        html_url="https://github.com/example/repo/issues/1",
        author="test-user",
    )


def test_classifies_bug():
    issue = make_issue("Application crash on startup")
    assert classify_issue(issue) == "bug"


def test_classifies_feature():
    issue = make_issue("Add support for CSV exports")
    assert classify_issue(issue) == "feature"


def test_classifies_documentation():
    issue = make_issue("Fix typo in README")
    assert classify_issue(issue) == "documentation"


def test_classifies_question():
    issue = make_issue("How do I configure this library?")
    assert classify_issue(issue) == "question"


def test_classifies_other():
    issue = make_issue("Release version 2.0")
    assert classify_issue(issue) == "other"


def test_classify_issues_updates_categories():
    issues = [
        make_issue("Application error"),
        make_issue("Add new functionality"),
        make_issue("How to use this?"),
    ]

    result = classify_issues(issues)

    assert result is issues
    assert [issue.category for issue in result] == [
        "bug",
        "feature",
        "question",
    ]
