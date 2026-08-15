from tests.approvals.conftest import setup_project
from tests.tenancy_conftest_shared import user_id_of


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
