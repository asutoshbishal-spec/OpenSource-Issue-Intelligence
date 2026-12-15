import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from osii.duplicate_detector import (
    build_tfidf,
    cosine_similarity,
    find_duplicate_candidates,
    tokenize,
)
from osii.models import Issue


def make_issue(number, title, body=""):
    return Issue(
        id=number,
        number=number,
        title=title,
        body=body,
        state="open",
        html_url=f"https://github.com/example/repo/issues/{number}",
        author="test-user",
    )


def test_tokenize_converts_text_to_lowercase_words():
    assert tokenize("Fix API_Error in Version 2.0!") == [
        "fix",
        "api_error",
        "in",
        "version",
        "2",
        "0",
    ]


def test_build_tfidf_returns_one_vector_per_document():
    vectors = build_tfidf(
        [
            "python error",
            "python feature",
        ]
    )

    assert len(vectors) == 2
    assert "python" in vectors[0]
    assert "error" in vectors[0]
    assert "feature" in vectors[1]


def test_build_tfidf_handles_empty_documents():
    vectors = build_tfidf(["", "python error"])

    assert vectors[0] == {}
    assert vectors[1]


def test_cosine_similarity_of_identical_vectors_is_one():
    vector = {"python": 1.0, "error": 2.0}

    assert cosine_similarity(vector, vector) == pytest.approx(1.0)


def test_cosine_similarity_of_unrelated_vectors_is_zero():
    assert (
        cosine_similarity(
            {"python": 1.0},
            {"database": 1.0},
        )
        == 0.0
    )


def test_cosine_similarity_handles_empty_vectors():
    assert cosine_similarity({}, {"python": 1.0}) == 0.0


def test_find_duplicate_candidates_detects_similar_issues():
    issues = [
        make_issue(1, "Application crashes during startup"),
        make_issue(2, "Application crashes on startup"),
        make_issue(3, "Add a new export feature"),
    ]

    candidates = find_duplicate_candidates(issues, threshold=0.35)

    assert len(candidates) == 1
    assert candidates[0]["issue_1"] == 1
    assert candidates[0]["issue_2"] == 2
    assert candidates[0]["similarity"] >= 0.35


def test_find_duplicate_candidates_returns_empty_for_one_issue():
    assert find_duplicate_candidates([make_issue(1, "Application crash")]) == []


def test_find_duplicate_candidates_rejects_invalid_threshold():
    with pytest.raises(ValueError):
        find_duplicate_candidates(
            [make_issue(1, "First issue"), make_issue(2, "Second issue")],
            threshold=1.5,
        )
