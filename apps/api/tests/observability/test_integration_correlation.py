"""A 016 external integration call (GitHub issue creation) produces telemetry containing its
execution ID (feature 021, FR-008, SC-004)."""
import httpx

from tests.integrations.github.conftest import (
    GITHUB_ISSUE_BODY,
    connect_and_link,
    new_client_for,
    seed_project_membership,
    setup_project_with_task,
    user_id_of,
)
from tests.observability.conftest import capture_structured_logs


def _mock_github_issue_success(monkeypatch):
    def handler(request):
        return httpx.Response(201, json=GITHUB_ISSUE_BODY)

    monkeypatch.setattr(
        "agenith.integrations.github.domain.github_client.build_http_client",
        lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
    )


class TestIntegrationCorrelation:
    def test_integration_call_id_appears_in_telemetry_produced_during_the_call(
        self, client, sent_emails, monkeypatch
    ):
        org, _, project, task = setup_project_with_task(client, sent_emails, "obs-integration-corr")
        connect_and_link(client, org["id"], project["id"], monkeypatch)

        submit = client.post(
            f"/tasks/{task['id']}/integrations/github/issue", json={"title": "T", "body": "B"}
        ).json()

        _mock_github_issue_success(monkeypatch)
        approver = new_client_for(client, sent_emails, "obs-integration-corr-approver@example.com")
        seed_project_membership(user_id_of(approver), project["id"], role="MEMBER", approver=True)

        decide = approver.post(
            f"/projects/{project['id']}/approvals/requests/{submit['approval_request_id']}/decisions",
            json={"decision": "approve", "rationale": "ok"},
        )
        assert decide.status_code == 201, decide.text

        # 016's finalize is poll-on-read (research.md Decision 3) — the actual GitHub call (and
        # this feature's execution_context wrapping it) happens on the next status read, not on
        # the decide call itself.
        with capture_structured_logs() as entries:
            status_resp = client.get(f"/tasks/{task['id']}/integrations/github/issue")
            assert status_resp.status_code == 200, status_resp.text

            assert any("integration_call_id" in e for e in entries()), "no log line carried integration_call_id"
