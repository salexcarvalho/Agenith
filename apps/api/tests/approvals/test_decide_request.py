from tests.approvals.conftest import setup_project
from tests.tenancy_conftest_shared import (
    new_client_for,
    seed_project_membership,
    seed_workspace_membership,
    user_id_of,
)


def _create_pending_request(client, project, actor_id, risk_class="EXTERNAL_WRITE"):
    resp = client.post(
        "/internal/approvals/check",
        json={"risk_class": risk_class, "project_id": project["id"], "actor_id": actor_id, "action_context": {}},
    )
    return resp.json()["request_id"]


class TestDecideRequest:
    def test_eligible_approver_approves_with_rationale(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "approve")
        pm_id = str(user_id_of(client))
        request_id = _create_pending_request(client, project, pm_id)

        approver = new_client_for(client, sent_emails, "approver-approve@example.com")
        seed_project_membership(user_id_of(approver), project["id"], role="MEMBER", approver=True)

        resp = approver.post(
            f"/projects/{project['id']}/approvals/requests/{request_id}/decisions",
            json={"decision": "approve", "rationale": "Looks safe, reviewed the diff."},
        )
        assert resp.status_code == 201

        detail = client.get(f"/projects/{project['id']}/approvals/requests/{request_id}").json()
        assert detail["status"] == "approved"
        assert len(detail["decisions"]) == 1
        assert detail["decisions"][0]["rationale"] == "Looks safe, reviewed the diff."

    def test_eligible_approver_rejects_with_rationale(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "reject")
        pm_id = str(user_id_of(client))
        request_id = _create_pending_request(client, project, pm_id)

        approver = new_client_for(client, sent_emails, "approver-reject@example.com")
        seed_project_membership(user_id_of(approver), project["id"], role="MEMBER", approver=True)

        resp = approver.post(
            f"/projects/{project['id']}/approvals/requests/{request_id}/decisions",
            json={"decision": "reject", "rationale": "Not aligned with current scope."},
        )
        assert resp.status_code == 201

        detail = client.get(f"/projects/{project['id']}/approvals/requests/{request_id}").json()
        assert detail["status"] == "rejected"

    def test_self_approval_rejected(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "self-approval")
        pm_id = str(user_id_of(client))
        request_id = _create_pending_request(client, project, pm_id)

        resp = client.post(
            f"/projects/{project['id']}/approvals/requests/{request_id}/decisions",
            json={"decision": "approve", "rationale": "I approve my own action."},
        )
        assert resp.status_code == 403
        assert resp.json()["detail"]["error"]["code"] == "self_approval_rejected"

    def test_decision_without_rationale_rejected(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "no-rationale")
        pm_id = str(user_id_of(client))
        request_id = _create_pending_request(client, project, pm_id)

        approver = new_client_for(client, sent_emails, "approver-no-rationale@example.com")
        seed_project_membership(user_id_of(approver), project["id"], role="MEMBER", approver=True)

        resp = approver.post(
            f"/projects/{project['id']}/approvals/requests/{request_id}/decisions",
            json={"decision": "approve", "rationale": ""},
        )
        assert resp.status_code == 400
        assert resp.json()["detail"]["error"]["code"] == "rationale_required"

    def test_non_eligible_member_decision_attempt_rejected(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "non-eligible")
        pm_id = str(user_id_of(client))
        request_id = _create_pending_request(client, project, pm_id)

        plain_member = new_client_for(client, sent_emails, "plain-member@example.com")
        seed_project_membership(user_id_of(plain_member), project["id"], role="MEMBER", approver=False)

        resp = plain_member.post(
            f"/projects/{project['id']}/approvals/requests/{request_id}/decisions",
            json={"decision": "approve", "rationale": "trying anyway"},
        )
        assert resp.status_code == 403
        assert resp.json()["detail"]["error"]["code"] == "not_eligible_approver"

    def test_already_terminal_request_decision_attempt_rejected(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "terminal")
        pm_id = str(user_id_of(client))
        request_id = _create_pending_request(client, project, pm_id)

        approver = new_client_for(client, sent_emails, "approver-terminal@example.com")
        seed_project_membership(user_id_of(approver), project["id"], role="MEMBER", approver=True)
        approver.post(
            f"/projects/{project['id']}/approvals/requests/{request_id}/decisions",
            json={"decision": "approve", "rationale": "first decision"},
        )

        resp = approver.post(
            f"/projects/{project['id']}/approvals/requests/{request_id}/decisions",
            json={"decision": "approve", "rationale": "second attempt"},
        )
        assert resp.status_code == 403
        assert resp.json()["detail"]["error"]["code"] == "request_not_pending"

    def test_escalated_decision_succeeds_via_workspace_owner(self, client, sent_emails):
        """Deadlock scenario (CHK004): the sole PROJECT_MANAGER initiates the request, so eligible
        approvers escalate to the Workspace OWNER/ADMIN tier.
        """
        _org, ws, project = setup_project(client, sent_emails, "escalation")
        pm_id = str(user_id_of(client))
        request_id = _create_pending_request(client, project, pm_id)

        ws_admin = new_client_for(client, sent_emails, "ws-admin-decide@example.com")
        seed_workspace_membership(user_id_of(ws_admin), ws["id"], role="ADMIN")

        resp = ws_admin.post(
            f"/projects/{project['id']}/approvals/requests/{request_id}/decisions",
            json={"decision": "approve", "rationale": "Escalated approval, sole PM was initiator."},
        )
        assert resp.status_code == 201

        detail = client.get(f"/projects/{project['id']}/approvals/requests/{request_id}").json()
        assert detail["status"] == "approved"
