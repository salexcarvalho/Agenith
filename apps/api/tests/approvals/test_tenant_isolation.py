from tests.approvals.conftest import setup_project
from tests.tenancy_conftest_shared import new_client_for, seed_project_membership, user_id_of


class TestTenantIsolation:
    def test_non_administrator_set_policy_attempt_denied(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "non-admin")
        plain_member = new_client_for(client, sent_emails, "plain-non-admin@example.com")
        seed_project_membership(user_id_of(plain_member), project["id"], role="MEMBER", approver=False)

        resp = plain_member.put(
            f"/project/{project['id']}/approvals/policy/INTERNAL_WRITE",
            json={"autonomy_level": "SUPERVISED"},
        )
        assert resp.status_code == 403

    def test_non_member_set_policy_attempt_gets_404(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "non-member-policy")
        stranger = new_client_for(client, sent_emails, "stranger-policy@example.com")

        resp = stranger.put(
            f"/project/{project['id']}/approvals/policy/INTERNAL_WRITE",
            json={"autonomy_level": "SUPERVISED"},
        )
        assert resp.status_code == 404

    def test_non_member_cannot_view_requests(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "non-member-requests")
        stranger = new_client_for(client, sent_emails, "stranger-requests@example.com")

        resp = stranger.get(f"/projects/{project['id']}/approvals/requests")
        assert resp.status_code == 404

    def test_non_member_decision_attempt_gets_404(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "non-member-decide")
        pm_id = str(user_id_of(client))
        check = client.post(
            "/internal/approvals/check",
            json={"risk_class": "EXTERNAL_WRITE", "project_id": project["id"], "actor_id": pm_id, "action_context": {}},
        ).json()
        request_id = check["request_id"]

        stranger = new_client_for(client, sent_emails, "stranger-decide@example.com")
        resp = stranger.post(
            f"/projects/{project['id']}/approvals/requests/{request_id}/decisions",
            json={"decision": "approve", "rationale": "not my project"},
        )
        assert resp.status_code == 404
