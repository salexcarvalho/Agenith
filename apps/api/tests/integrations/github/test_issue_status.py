import httpx

from tests.integrations.github.conftest import (
    GITHUB_ISSUE_BODY,
    connect_and_link,
    new_client_for,
    seed_project_membership,
    setup_project_with_task,
    user_id_of,
)


class TestIssueStatus:
    def test_get_status_reflects_created_issue(self, client, sent_emails, monkeypatch):
        org, _, project, task = setup_project_with_task(client, sent_emails, "status")
        connect_and_link(client, org["id"], project["id"], monkeypatch)
        submit = client.post(f"/tasks/{task['id']}/integrations/github/issue", json={"title": "T", "body": "B"}).json()

        def handler(request):
            return httpx.Response(201, json=GITHUB_ISSUE_BODY)

        monkeypatch.setattr(
            "agenith.integrations.github.domain.github_client.build_http_client",
            lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
        )
        approver = new_client_for(client, sent_emails, "gh-status-approver@example.com")
        seed_project_membership(user_id_of(approver), project["id"], role="MEMBER", approver=True)
        approver.post(
            f"/projects/{project['id']}/approvals/requests/{submit['approval_request_id']}/decisions",
            json={"decision": "approve", "rationale": "ok"},
        )

        status_resp = client.get(f"/tasks/{task['id']}/integrations/github/issue")
        assert status_resp.status_code == 200
        body = status_resp.json()
        assert body["external_id"] == "42"
        assert body["external_url"] == GITHUB_ISSUE_BODY["html_url"]
        assert body["status"] == "created"

    def test_get_status_404_before_any_creation(self, client, sent_emails):
        _org, _, _project, task = setup_project_with_task(client, sent_emails, "status-none")
        resp = client.get(f"/tasks/{task['id']}/integrations/github/issue")
        assert resp.status_code == 404
