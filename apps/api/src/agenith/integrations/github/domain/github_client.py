"""GitHub REST API adapter (feature 016, research.md Decision 1). Plain httpx JSON calls, no
vendor SDK (Constitution VII). Never logs or raises the raw access token — failures are
normalized to `GithubCallFailed` with a fixed error code only.
"""
from __future__ import annotations

from dataclasses import dataclass

import httpx

from agenith.ai.infrastructure.http_client import build_http_client
from agenith.integrations.github.domain.errors import GithubCallFailed

_BASE_URL = "https://api.github.com"


@dataclass(frozen=True)
class NormalizedIssue:
    external_id: str
    external_url: str
    state: str


@dataclass(frozen=True)
class NormalizedRepository:
    owner: str
    name: str


class GithubClient:
    def create_issue(self, access_token: str, owner: str, repo: str, title: str, body: str) -> NormalizedIssue:
        client = build_http_client()
        try:
            response = client.post(
                f"{_BASE_URL}/repos/{owner}/{repo}/issues",
                headers=self._headers(access_token),
                json={"title": title, "body": body},
            )
            response.raise_for_status()
        except httpx.HTTPError:
            raise GithubCallFailed("github_call_failed") from None
        finally:
            client.close()

        data = response.json()
        return NormalizedIssue(external_id=str(data["number"]), external_url=data["html_url"], state=data["state"])

    def get_issue(self, access_token: str, owner: str, repo: str, issue_number: str) -> NormalizedIssue:
        client = build_http_client()
        try:
            response = client.get(
                f"{_BASE_URL}/repos/{owner}/{repo}/issues/{issue_number}", headers=self._headers(access_token)
            )
            response.raise_for_status()
        except httpx.HTTPError:
            raise GithubCallFailed("github_call_failed") from None
        finally:
            client.close()

        data = response.json()
        return NormalizedIssue(external_id=str(data["number"]), external_url=data["html_url"], state=data["state"])

    def get_authenticated_user_login(self, access_token: str) -> str:
        """Verifies the token and returns the connected account's login (data-model.md's
        `github_account_login` display metadata) — a real credential-validity check at connect
        time, not just an opaque string stored blind."""
        client = build_http_client()
        try:
            response = client.get(f"{_BASE_URL}/user", headers=self._headers(access_token))
            response.raise_for_status()
        except httpx.HTTPError:
            raise GithubCallFailed("invalid_credential") from None
        finally:
            client.close()

        return response.json()["login"]

    def list_repositories(self, access_token: str) -> list[NormalizedRepository]:
        client = build_http_client()
        try:
            response = client.get(f"{_BASE_URL}/user/repos", headers=self._headers(access_token))
            response.raise_for_status()
        except httpx.HTTPError:
            raise GithubCallFailed("github_call_failed") from None
        finally:
            client.close()

        return [NormalizedRepository(owner=r["owner"]["login"], name=r["name"]) for r in response.json()]

    def _headers(self, access_token: str) -> dict:
        return {"Authorization": f"Bearer {access_token}", "Accept": "application/vnd.github+json"}
