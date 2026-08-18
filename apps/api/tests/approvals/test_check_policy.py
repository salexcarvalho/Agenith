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

    def test_invalid_risk_class_is_a_clean_400_not_a_500(self, client, sent_emails):
        """Regression: an unrecognized `risk_class` (e.g. a typo like `READ_ONLY` instead of the
        real `READ`) raised an unhandled `ValueError` from `RiskClass(...)`, surfacing as a raw
        500 — this endpoint is also called internally by other modules (e.g. agent execution) on
        every risk-gated action, so a malformed value must fail cleanly, not crash the request."""
        _org, _ws, project = setup_project(client, sent_emails, "invalid-risk-class")
        actor_id = str(user_id_of(client))
        resp = _check(client, project["id"], "READ_ONLY", actor_id)
        assert resp.status_code == 400
        assert resp.json()["detail"]["error"]["code"] == "invalid_risk_class"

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
