import math
import re
from collections import Counter

from .models import Issue


def tokenize(text: str) -> list[str]:
    """Convert text into lowercase word tokens."""
    return re.findall(r"\b[a-z0-9_]+\b", text.lower())


def build_tfidf(documents: list[str]) -> list[dict[str, float]]:
    """Build TF-IDF vectors using standard Python."""
    tokenized = [tokenize(doc) for doc in documents]
    document_count = len(tokenized)

    document_frequency = Counter()

    for tokens in tokenized:
        document_frequency.update(set(tokens))

    vectors = []

    for tokens in tokenized:
        term_counts = Counter(tokens)
        total_terms = len(tokens)
        vector = {}

        if total_terms == 0:
            vectors.append(vector)
            continue

        for term, count in term_counts.items():
            term_frequency = count / total_terms
            inverse_document_frequency = (
                math.log((1 + document_count) / (1 + document_frequency[term])) + 1
            )

            vector[term] = term_frequency * inverse_document_frequency

        vectors.append(vector)

    return vectors


def cosine_similarity(
    vector_a: dict[str, float],
    vector_b: dict[str, float],
) -> float:
    """Calculate cosine similarity between two sparse vectors."""
    if not vector_a or not vector_b:
        return 0.0

    common_terms = set(vector_a) & set(vector_b)

    dot_product = sum(vector_a[term] * vector_b[term] for term in common_terms)

    magnitude_a = math.sqrt(sum(value**2 for value in vector_a.values()))
    magnitude_b = math.sqrt(sum(value**2 for value in vector_b.values()))

    if magnitude_a == 0 or magnitude_b == 0:
        return 0.0

    return dot_product / (magnitude_a * magnitude_b)


def find_duplicate_candidates(
    issues: list[Issue],
    threshold: float = 0.35,
) -> list[dict]:
    """Find pairs of issues with similar text for human review."""
    if not 0 <= threshold <= 1:
        raise ValueError("threshold must be between 0 and 1.")

    if len(issues) < 2:
        return []

    documents = [issue.searchable_text() for issue in issues]
    vectors = build_tfidf(documents)

    candidates = []

    for i in range(len(issues)):
        for j in range(i + 1, len(issues)):
            similarity = cosine_similarity(vectors[i], vectors[j])

            if similarity >= threshold:
                candidates.append(
                    {
                        "issue_1": issues[i].number,
                        "title_1": issues[i].title,
                        "issue_2": issues[j].number,
                        "title_2": issues[j].title,
                        "similarity": round(similarity, 4),
                    }
                )

    return sorted(
        candidates,
        key=lambda item: item["similarity"],
        reverse=True,
    )
