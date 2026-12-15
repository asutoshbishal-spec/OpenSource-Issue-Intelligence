import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from osii.github_client import GitHubAPIError, GitHubClient


def make_response(status_code=200, data=None, headers=None):
    response = Mock()
    response.status_code = status_code
    response.ok = 200 <= status_code < 400
    response.headers = headers or {}
    response.json.return_value = data
    return response


def test_parse_repository_owner_and_repo():
    assert GitHubClient.parse_repository("psf/requests") == (
        "psf",
        "requests",
    )


def test_parse_repository_github_url_with_git_suffix():
    assert GitHubClient.parse_repository("https://github.com/psf/requests.git/") == (
        "psf",
        "requests",
    )


def test_parse_repository_rejects_invalid_input():
    with pytest.raises(ValueError):
        GitHubClient.parse_repository("invalid-repository-input")


def test_client_adds_token_header():
    client = GitHubClient(token="test-token")

    assert client.session.headers["Authorization"] == "Bearer test-token"


def test_fetch_open_issues_excludes_pull_requests(monkeypatch):
    client = GitHubClient()

    response = make_response(
        data=[
            {"id": 1, "title": "Normal issue"},
            {"id": 2, "title": "Pull request", "pull_request": {}},
        ]
    )

    monkeypatch.setattr(client.session, "get", Mock(return_value=response))

    issues, is_complete = client.fetch_open_issues("psf/requests")

    assert len(issues) == 1
    assert issues[0]["title"] == "Normal issue"
    assert is_complete is True  # Short page means complete fetch


def test_fetch_open_issues_stops_after_short_page(monkeypatch):
    client = GitHubClient()

    response = make_response(
        data=[
            {"id": 1, "title": "First issue"},
        ]
    )

    mock_get = Mock(return_value=response)
    monkeypatch.setattr(client.session, "get", mock_get)

    issues, is_complete = client.fetch_open_issues(
        "psf/requests",
        max_pages=3,
        per_page=10,
    )

    assert len(issues) == 1
    assert mock_get.call_count == 1
    assert is_complete is True  # Short page means complete fetch


def test_full_page_without_pull_requests_at_page_limit_is_incomplete(monkeypatch):
    client = GitHubClient()
    response = make_response(
        data=[
            {"id": 1, "title": "Issue 1"},
            {"id": 2, "title": "Issue 2"},
            {"id": 3, "title": "Issue 3"},
        ]
    )
    monkeypatch.setattr(client.session, "get", Mock(return_value=response))

    issues, is_complete = client.fetch_open_issues(
        "psf/requests", max_pages=1, per_page=3
    )

    assert len(issues) == 3
    assert is_complete is False


def test_full_raw_page_with_pull_requests_is_incomplete(monkeypatch):
    client = GitHubClient()
    page_data = [{"id": i, "title": f"Issue {i}"} for i in range(1, 81)] + [
        {"id": i, "title": f"Pull request {i}", "pull_request": {}}
        for i in range(81, 101)
    ]
    monkeypatch.setattr(
        client.session,
        "get",
        Mock(return_value=make_response(data=page_data)),
    )

    issues, is_complete = client.fetch_open_issues(
        "psf/requests", max_pages=1, per_page=100
    )

    assert len(issues) == 80
    assert is_complete is False


def test_short_final_page_is_complete(monkeypatch):
    client = GitHubClient()
    responses = [
        make_response(
            data=[
                {"id": 1, "title": "Issue 1"},
                {"id": 2, "title": "Issue 2"},
                {"id": 3, "title": "Issue 3"},
            ]
        ),
        make_response(data=[{"id": 4, "title": "Issue 4"}]),
    ]
    mock_get = Mock(side_effect=responses)
    monkeypatch.setattr(client.session, "get", mock_get)

    issues, is_complete = client.fetch_open_issues(
        "psf/requests", max_pages=3, per_page=3
    )

    assert len(issues) == 4
    assert mock_get.call_count == 2
    assert is_complete is True


def test_empty_response_is_complete(monkeypatch):
    client = GitHubClient()
    mock_get = Mock(return_value=make_response(data=[]))
    monkeypatch.setattr(client.session, "get", mock_get)

    issues, is_complete = client.fetch_open_issues(
        "psf/requests", max_pages=3, per_page=3
    )

    assert issues == []
    assert mock_get.call_count == 1
    assert is_complete is True


def test_fetch_open_issues_rejects_invalid_pagination():
    client = GitHubClient()

    with pytest.raises(ValueError):
        client.fetch_open_issues("psf/requests", max_pages=11)

    with pytest.raises(ValueError):
        client.fetch_open_issues("psf/requests", per_page=101)


@pytest.mark.parametrize(
    ("status_code", "message"),
    [
        (404, "Repository not found"),
        (403, "GitHub access denied"),
        (422, "GitHub rejected"),
        (500, "GitHub server error"),
    ],
)
def test_fetch_open_issues_handles_http_errors(
    monkeypatch,
    status_code,
    message,
):
    client = GitHubClient()
    response = make_response(status_code=status_code)

    monkeypatch.setattr(client.session, "get", Mock(return_value=response))

    with pytest.raises(GitHubAPIError, match=message):
        client.fetch_open_issues("psf/requests")


def test_fetch_open_issues_handles_network_error(monkeypatch):
    client = GitHubClient()

    mock_get = Mock(side_effect=requests.ConnectionError("Connection unavailable"))
    monkeypatch.setattr(client.session, "get", mock_get)

    with pytest.raises(GitHubAPIError, match="Network error"):
        client.fetch_open_issues("psf/requests")


def test_fetch_open_issues_handles_invalid_json(monkeypatch):
    client = GitHubClient()

    response = make_response()
    response.json.side_effect = ValueError("Invalid JSON")

    monkeypatch.setattr(client.session, "get", Mock(return_value=response))

    with pytest.raises(GitHubAPIError, match="invalid JSON"):
        client.fetch_open_issues("psf/requests")


def test_fetch_open_issues_handles_unexpected_response(monkeypatch):
    client = GitHubClient()

    response = make_response(data={"message": "Unexpected object"})

    monkeypatch.setattr(client.session, "get", Mock(return_value=response))

    with pytest.raises(GitHubAPIError, match="Unexpected response format"):
        client.fetch_open_issues("psf/requests")


def test_fetch_open_issues_incomplete_fetch_when_max_pages_hit(monkeypatch):
    client = GitHubClient()

    # Return full pages for all max_pages
    def full_page_response(*args, **kwargs):
        params = kwargs.get("params", {})
        page = params.get("page", 1)
        if page <= 2:
            return make_response(
                data=[
                    {"id": i, "title": f"Issue {i}"}
                    for i in range((page - 1) * 3 + 1, page * 3 + 1)
                ]
            )
        return make_response(data=[])

    mock_get = Mock(side_effect=full_page_response)
    monkeypatch.setattr(client.session, "get", mock_get)

    issues, is_complete = client.fetch_open_issues(
        "psf/requests",
        max_pages=2,
        per_page=3,
    )

    assert len(issues) == 6
    assert mock_get.call_count == 2
    assert is_complete is False  # Hit max_pages, fetch is incomplete


def test_fetch_open_issues_complete_fetch_with_fewer_issues(monkeypatch):
    client = GitHubClient()

    response = make_response(
        data=[
            {"id": 1, "title": "Issue 1"},
            {"id": 2, "title": "Issue 2"},
        ]
    )

    mock_get = Mock(return_value=response)
    monkeypatch.setattr(client.session, "get", mock_get)

    issues, is_complete = client.fetch_open_issues(
        "psf/requests",
        max_pages=10,
        per_page=100,
    )

    assert len(issues) == 2
    assert is_complete is True  # Short page means complete fetch
