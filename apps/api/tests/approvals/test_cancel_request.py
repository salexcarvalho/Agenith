from tests.approvals.conftest import setup_project
from tests.tenancy_conftest_shared import new_client_for, seed_project_membership, user_id_of


class TestCancelRequest:
    def test_cancel_pending_request_transitions_to_cancelled(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "cancel")
        pm_id = str(user_id_of(client))
        check = client.post(
            "/internal/approvals/check",
            json={"risk_class": "EXTERNAL_WRITE", "project_id": project["id"], "actor_id": pm_id, "action_context": {}},
        ).json()
        request_id = check["request_id"]

        resp = client.post(f"/projects/{project['id']}/approvals/requests/{request_id}/cancel")
        assert resp.status_code == 200
        assert resp.json()["status"] == "cancelled"

        detail = client.get(f"/projects/{project['id']}/approvals/requests/{request_id}").json()
        assert detail["status"] == "cancelled"

    def test_cancel_already_terminal_request_rejected(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "cancel-terminal")
        pm_id = str(user_id_of(client))
        check = client.post(
            "/internal/approvals/check",
            json={"risk_class": "EXTERNAL_WRITE", "project_id": project["id"], "actor_id": pm_id, "action_context": {}},
        ).json()
        request_id = check["request_id"]

        client.post(f"/projects/{project['id']}/approvals/requests/{request_id}/cancel")
        resp = client.post(f"/projects/{project['id']}/approvals/requests/{request_id}/cancel")
        assert resp.status_code == 409
        assert resp.json()["detail"]["error"]["code"] == "request_already_terminal"

    def test_cancel_forbidden_for_non_initiator(self, client, sent_emails):
        """Regression (feature 026): a Project member who did not initiate the request must
        not be able to cancel it — only the actual initiator can."""
        _org, _ws, project = setup_project(client, sent_emails, "cancel-non-initiator")
        pm_id = str(user_id_of(client))
        check = client.post(
            "/internal/approvals/check",
            json={"risk_class": "EXTERNAL_WRITE", "project_id": project["id"], "actor_id": pm_id, "action_context": {}},
        ).json()
        request_id = check["request_id"]

        other_client = new_client_for(client, sent_emails, "cancel-non-initiator-other@example.com")
        other_id = user_id_of(other_client)
        seed_project_membership(other_id, project["id"], "MEMBER")

        forbidden = other_client.post(f"/projects/{project['id']}/approvals/requests/{request_id}/cancel")
        assert forbidden.status_code == 403
        assert forbidden.json()["detail"]["error"]["code"] == "not_request_initiator"

        still_pending = client.get(f"/projects/{project['id']}/approvals/requests/{request_id}").json()
        assert still_pending["status"] == "pending"

        allowed = client.post(f"/projects/{project['id']}/approvals/requests/{request_id}/cancel")
        assert allowed.status_code == 200
        assert allowed.json()["status"] == "cancelled"
