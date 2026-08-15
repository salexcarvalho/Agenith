from tests.speckit.conftest import create_approved_idea, new_client_for, setup_project
from tests.tenancy_conftest_shared import seed_project_membership, user_id_of


def _second_approver(client, sent_emails, project_id):
    other = new_client_for(client, sent_emails, "speckit-approver@example.com")
    seed_project_membership(user_id_of(other), project_id, role="MEMBER", approver=True)
    return other


class TestExport:
    def test_request_export_creates_pending_approval(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "export-pending")
        idea = create_approved_idea(client, project["id"])
        context = client.post(
            f"/projects/{project['id']}/speckit/contexts", json={"idea_ids": [idea["id"]], "task_ids": []}
        ).json()

        resp = client.post(f"/projects/{project['id']}/speckit/contexts/{context['id']}/export")
        assert resp.status_code == 202, resp.text
        body = resp.json()
        assert body["status"] == "pending_approval"
        assert body["approval_request_id"]

    def test_approval_finalizes_export_matching_original_snapshot(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "export-approve")
        idea = create_approved_idea(client, project["id"], "Snapshot Title")
        context = client.post(
            f"/projects/{project['id']}/speckit/contexts", json={"idea_ids": [idea["id"]], "task_ids": []}
        ).json()
        export_req = client.post(f"/projects/{project['id']}/speckit/contexts/{context['id']}/export").json()

        client.patch(f"/ideas/{idea['id']}", json={"title": "Changed After Request"})

        approver = _second_approver(client, sent_emails, project["id"])
        decide = approver.post(
            f"/projects/{project['id']}/approvals/requests/{export_req['approval_request_id']}/decisions",
            json={"decision": "approve", "rationale": "looks good"},
        )
        assert decide.status_code == 201, decide.text

        refetched = client.get(f"/projects/{project['id']}/speckit/contexts/{context['id']}").json()
        exports = client.get(f"/projects/{project['id']}/speckit/exports").json()
        assert len(exports) == 1
        export_detail = client.get(f"/projects/{project['id']}/speckit/exports/{exports[0]['id']}").json()
        assert "Snapshot Title" in export_detail["export_content"]
        assert "Changed After Request" not in export_detail["export_content"]
        assert export_detail["approval_request_id"] == export_req["approval_request_id"]
        assert refetched["submitted_for_export"] is True

    def test_rejection_produces_no_export_and_allows_resubmission(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "export-reject")
        idea = create_approved_idea(client, project["id"])
        context = client.post(
            f"/projects/{project['id']}/speckit/contexts", json={"idea_ids": [idea["id"]], "task_ids": []}
        ).json()
        export_req = client.post(f"/projects/{project['id']}/speckit/contexts/{context['id']}/export").json()

        approver = _second_approver(client, sent_emails, project["id"])
        approver.post(
            f"/projects/{project['id']}/approvals/requests/{export_req['approval_request_id']}/decisions",
            json={"decision": "reject", "rationale": "not ready"},
        )

        client.get(f"/projects/{project['id']}/speckit/contexts/{context['id']}")
        assert client.get(f"/projects/{project['id']}/speckit/exports").json() == []

        resubmit = client.post(f"/projects/{project['id']}/speckit/contexts/{context['id']}/export")
        assert resubmit.status_code == 202

    def test_finalized_export_traceable_to_approval_decision(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "export-traceable")
        idea = create_approved_idea(client, project["id"])
        context = client.post(
            f"/projects/{project['id']}/speckit/contexts", json={"idea_ids": [idea["id"]], "task_ids": []}
        ).json()
        export_req = client.post(f"/projects/{project['id']}/speckit/contexts/{context['id']}/export").json()

        approver = _second_approver(client, sent_emails, project["id"])
        approver.post(
            f"/projects/{project['id']}/approvals/requests/{export_req['approval_request_id']}/decisions",
            json={"decision": "approve", "rationale": "ok"},
        )
        client.get(f"/projects/{project['id']}/speckit/contexts/{context['id']}")

        exports = client.get(f"/projects/{project['id']}/speckit/exports").json()
        assert exports[0]["approval_request_id"] == export_req["approval_request_id"]
