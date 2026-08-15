import httpx

from tests.integrations.github.conftest import (
    GITHUB_ISSUE_BODY,
    connect_and_link,
    new_client_for,
    seed_project_membership,
    setup_project_with_task,
    user_id_of,
)


def _mock_github_issue_success(monkeypatch):
    def handler(request):
        return httpx.Response(201, json=GITHUB_ISSUE_BODY)

    monkeypatch.setattr(
        "agenith.integrations.github.domain.github_client.build_http_client",
        lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
    )


def _second_approver(client, sent_emails, project_id):
    other = new_client_for(client, sent_emails, "gh-approver@example.com")
    seed_project_membership(user_id_of(other), project_id, role="MEMBER", approver=True)
    return other


class TestCreateIssue:
    def test_submit_creates_pending_approval(self, client, sent_emails, monkeypatch):
        org, _, project, task = setup_project_with_task(client, sent_emails, "create-pending")
        connect_and_link(client, org["id"], project["id"], monkeypatch)

        resp = client.post(f"/tasks/{task['id']}/integrations/github/issue", json={"title": "T", "body": "B"})
        assert resp.status_code == 202, resp.text
        body = resp.json()
        assert body["status"] == "pending_approval"
        assert body["approval_request_id"]

    def test_approval_creates_issue_and_populates_ref(self, client, sent_emails, monkeypatch):
        org, _, project, task = setup_project_with_task(client, sent_emails, "create-approve")
        connect_and_link(client, org["id"], project["id"], monkeypatch)

        submit = client.post(f"/tasks/{task['id']}/integrations/github/issue", json={"title": "T", "body": "B"}).json()

        _mock_github_issue_success(monkeypatch)
        approver = _second_approver(client, sent_emails, project["id"])
        decide = approver.post(
            f"/projects/{project['id']}/approvals/requests/{submit['approval_request_id']}/decisions",
            json={"decision": "approve", "rationale": "ok"},
        )
        assert decide.status_code == 201, decide.text

        status_resp = client.get(f"/tasks/{task['id']}/integrations/github/issue")
        assert status_resp.status_code == 200, status_resp.text
        body = status_resp.json()
        assert body["external_id"] == "42"
        assert body["status"] == "created"

    def test_rejection_produces_no_call_draft_remains_editable(self, client, sent_emails, monkeypatch):
        org, _, project, task = setup_project_with_task(client, sent_emails, "create-reject")
        connect_and_link(client, org["id"], project["id"], monkeypatch)
        submit = client.post(f"/tasks/{task['id']}/integrations/github/issue", json={"title": "T", "body": "B"}).json()

        approver = _second_approver(client, sent_emails, project["id"])
        approver.post(
            f"/projects/{project['id']}/approvals/requests/{submit['approval_request_id']}/decisions",
            json={"decision": "reject", "rationale": "not now"},
        )

        assert client.get(f"/tasks/{task['id']}/integrations/github/issue").status_code == 404

        resubmit = client.post(f"/tasks/{task['id']}/integrations/github/issue", json={"title": "T2", "body": "B2"})
        assert resubmit.status_code == 202

    def test_github_failure_after_approval_writes_no_row(self, client, sent_emails, monkeypatch):
        org, _, project, task = setup_project_with_task(client, sent_emails, "create-fail")
        connect_and_link(client, org["id"], project["id"], monkeypatch)
        submit = client.post(f"/tasks/{task['id']}/integrations/github/issue", json={"title": "T", "body": "B"}).json()

        def failing_handler(request):
            return httpx.Response(500, json={"error": "boom"})

        monkeypatch.setattr(
            "agenith.integrations.github.domain.github_client.build_http_client",
            lambda transport=None: httpx.Client(transport=httpx.MockTransport(failing_handler)),
        )
        approver = _second_approver(client, sent_emails, project["id"])
        approver.post(
            f"/projects/{project['id']}/approvals/requests/{submit['approval_request_id']}/decisions",
            json={"decision": "approve", "rationale": "ok"},
        )

        assert client.get(f"/tasks/{task['id']}/integrations/github/issue").status_code == 404

        _mock_github_issue_success(monkeypatch)
        retry = client.post(f"/tasks/{task['id']}/integrations/github/issue", json={"title": "T", "body": "B"})
        assert retry.status_code == 202

    def test_duplicate_creation_rejected(self, client, sent_emails, monkeypatch):
        org, _, project, task = setup_project_with_task(client, sent_emails, "create-dup")
        connect_and_link(client, org["id"], project["id"], monkeypatch)
        submit = client.post(f"/tasks/{task['id']}/integrations/github/issue", json={"title": "T", "body": "B"}).json()

        _mock_github_issue_success(monkeypatch)
        approver = _second_approver(client, sent_emails, project["id"])
        approver.post(
            f"/projects/{project['id']}/approvals/requests/{submit['approval_request_id']}/decisions",
            json={"decision": "approve", "rationale": "ok"},
        )
        client.get(f"/tasks/{task['id']}/integrations/github/issue")

        again = client.post(f"/tasks/{task['id']}/integrations/github/issue", json={"title": "T2", "body": "B2"})
        assert again.status_code == 400
        assert again.json()["detail"]["error"]["code"] == "duplicate_issue_link"
