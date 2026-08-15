import httpx

from tests.integrations.github.conftest import (
    GITHUB_USER_BODY,
    VALID_ACCESS_TOKEN,
    connect_and_link,
    new_client_for,
    seed_organization_membership,
    setup_project,
    setup_project_with_task,
    user_id_of,
)


def _mock_github_user(monkeypatch):
    def handler(request):
        return httpx.Response(200, json=GITHUB_USER_BODY)

    monkeypatch.setattr(
        "agenith.integrations.github.domain.github_client.build_http_client",
        lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
    )


class TestConnection:
    def test_connect_returns_masked_response_only(self, client, sent_emails, monkeypatch):
        org, _, _project = setup_project(client, sent_emails, "connect")
        _mock_github_user(monkeypatch)

        resp = client.post(
            f"/organizations/{org['id']}/integrations/github/connection", json={"access_token": VALID_ACCESS_TOKEN}
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert VALID_ACCESS_TOKEN not in str(body)
        assert body["masked_display"].endswith(VALID_ACCESS_TOKEN[-4:])
        assert body["github_account_login"] == "octocat-org"

    def test_non_owner_connect_denied(self, client, sent_emails, monkeypatch):
        org, _ws, _project = setup_project(client, sent_emails, "connect-denied")
        _mock_github_user(monkeypatch)

        member = new_client_for(client, sent_emails, "gh-member@example.com")
        seed_organization_membership(user_id_of(member), org["id"], role="MEMBER")

        resp = member.post(
            f"/organizations/{org['id']}/integrations/github/connection", json={"access_token": VALID_ACCESS_TOKEN}
        )
        assert resp.status_code == 403

    def test_revoked_connection_fails_cleanly_existing_links_remain_readable(self, client, sent_emails, monkeypatch):
        org, _, project, _task = setup_project_with_task(client, sent_emails, "revoke")
        link = connect_and_link(client, org["id"], project["id"], monkeypatch)

        revoke = client.delete(f"/organizations/{org['id']}/integrations/github/connection")
        assert revoke.status_code == 204

        links = client.get(f"/projects/{project['id']}/integrations/github/repositories").json()
        assert len(links) == 1
        assert links[0]["id"] == link["id"]

        new_link_attempt = client.post(
            f"/projects/{project['id']}/integrations/github/repositories",
            json={"repository_owner": "octocat", "repository_name": "other-repo"},
        )
        assert new_link_attempt.status_code == 400
        assert new_link_attempt.json()["detail"]["error"]["code"] == "no_active_connection"
