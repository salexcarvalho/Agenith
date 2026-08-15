"""Unit tests for the GitHub adapter (feature 016) — mocked HTTP via httpx.MockTransport, never a
real network call.
"""
import httpx
import pytest

from agenith.integrations.github.domain.errors import GithubCallFailed
from agenith.integrations.github.domain.github_client import GithubClient, NormalizedRepository


def _client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


class TestGithubClient:
    def test_get_authenticated_user_login(self, monkeypatch):
        def handler(request):
            assert request.headers["authorization"] == "Bearer tok-123"
            return httpx.Response(200, json={"login": "octocat-org"})

        monkeypatch.setattr(
            "agenith.integrations.github.domain.github_client.build_http_client",
            lambda transport=None: _client(handler),
        )
        login = GithubClient().get_authenticated_user_login("tok-123")
        assert login == "octocat-org"

    def test_create_issue_normalizes_response(self, monkeypatch):
        def handler(request):
            assert request.url.path == "/repos/octocat/hello-world/issues"
            return httpx.Response(
                201, json={"number": 42, "html_url": "https://github.com/octocat/hello-world/issues/42", "state": "open"}
            )

        monkeypatch.setattr(
            "agenith.integrations.github.domain.github_client.build_http_client",
            lambda transport=None: _client(handler),
        )
        issue = GithubClient().create_issue("tok-123", "octocat", "hello-world", "Title", "Body")
        assert issue.external_id == "42"
        assert issue.external_url == "https://github.com/octocat/hello-world/issues/42"

    def test_get_issue(self, monkeypatch):
        def handler(request):
            return httpx.Response(
                200, json={"number": 7, "html_url": "https://github.com/octocat/hello-world/issues/7", "state": "closed"}
            )

        monkeypatch.setattr(
            "agenith.integrations.github.domain.github_client.build_http_client",
            lambda transport=None: _client(handler),
        )
        issue = GithubClient().get_issue("tok-123", "octocat", "hello-world", "7")
        assert issue.state == "closed"

    def test_list_repositories(self, monkeypatch):
        def handler(request):
            return httpx.Response(200, json=[{"owner": {"login": "octocat"}, "name": "hello-world"}])

        monkeypatch.setattr(
            "agenith.integrations.github.domain.github_client.build_http_client",
            lambda transport=None: _client(handler),
        )
        repos = GithubClient().list_repositories("tok-123")
        assert repos == [NormalizedRepository(owner="octocat", name="hello-world")]

    def test_http_error_raises_github_call_failed_without_leaking_token(self, monkeypatch):
        def handler(request):
            return httpx.Response(500, json={"error": "boom"})

        monkeypatch.setattr(
            "agenith.integrations.github.domain.github_client.build_http_client",
            lambda transport=None: _client(handler),
        )
        with pytest.raises(GithubCallFailed) as exc_info:
            GithubClient().create_issue("ghp-super-secret-value", "octocat", "hello-world", "T", "B")
        assert "ghp-super-secret-value" not in str(exc_info.value)
