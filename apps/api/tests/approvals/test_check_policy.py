from tests.approvals.conftest import setup_project
from tests.tenancy_conftest_shared import user_id_of


def _check(client, project_id, risk_class, actor_id, note="x"):
    return client.post(
        "/internal/approvals/check",
        json={
            "risk_class": risk_class,
            "project_id": project_id,
            "actor_id": actor_id,
            "action_context": {"note": note},
        },
    )


class TestCheckPolicy:
    def test_auto_proceeds_with_no_request(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "auto")
        actor_id = str(user_id_of(client))
        resp = _check(client, project["id"], "READ", actor_id)
        assert resp.status_code == 200
        body = resp.json()
        assert body["outcome"] == "proceed"
        assert body["request_id"] is None

    def test_supervised_proceeds_and_logs(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "supervised")
        actor_id = str(user_id_of(client))
        client.put(
            f"/project/{project['id']}/approvals/policy/INTERNAL_WRITE",
            json={"autonomy_level": "SUPERVISED"},
        )
        resp = _check(client, project["id"], "INTERNAL_WRITE", actor_id)
        assert resp.status_code == 200
        body = resp.json()
        assert body["outcome"] == "proceed_with_log"
        assert body["request_id"] is None

    def test_human_required_blocks_and_creates_request(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "human-required")
        actor_id = str(user_id_of(client))
        resp = _check(client, project["id"], "EXTERNAL_WRITE", actor_id)
        assert resp.status_code == 200
        body = resp.json()
        assert body["outcome"] == "blocked_pending_approval"
        assert body["request_id"] is not None

        detail = client.get(f"/projects/{project['id']}/approvals/requests/{body['request_id']}").json()
        assert detail["status"] == "pending"

    def test_read_only_blocks_unconditionally_with_no_request(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "read-only")
        actor_id = str(user_id_of(client))
        client.put(
            f"/project/{project['id']}/approvals/policy/GENERATE", json={"autonomy_level": "READ_ONLY"}
        )
        resp = _check(client, project["id"], "GENERATE", actor_id)
        assert resp.status_code == 200
        body = resp.json()
        assert body["outcome"] == "blocked_unconditionally"
        assert body["request_id"] is None
