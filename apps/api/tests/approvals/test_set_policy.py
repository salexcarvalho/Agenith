from tests.approvals.conftest import setup_project


class TestSetPolicy:
    def test_set_policy_for_risk_class_persists(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "set")
        resp = client.put(
            f"/project/{project['id']}/approvals/policy/INTERNAL_WRITE",
            json={"autonomy_level": "SUPERVISED"},
        )
        assert resp.status_code == 200
        assert resp.json()["autonomy_level"] == "SUPERVISED"

        listing = client.get(f"/project/{project['id']}/approvals/policy").json()
        row = next(r for r in listing if r["risk_class"] == "INTERNAL_WRITE")
        assert row["autonomy_level"] == "SUPERVISED"
        assert row["is_default"] is False

    def test_auto_for_destructive_rejected(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "floor-destructive")
        resp = client.put(
            f"/project/{project['id']}/approvals/policy/DESTRUCTIVE", json={"autonomy_level": "AUTO"}
        )
        assert resp.status_code == 400
        assert resp.json()["detail"]["error"]["code"] == "policy_floor_violation"

    def test_supervised_for_security_sensitive_rejected(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "floor-security")
        resp = client.put(
            f"/project/{project['id']}/approvals/policy/SECURITY_SENSITIVE",
            json={"autonomy_level": "SUPERVISED"},
        )
        assert resp.status_code == 400
        assert resp.json()["detail"]["error"]["code"] == "policy_floor_violation"

    def test_policy_change_does_not_retroactively_alter_existing_request(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "non-retro")
        client.put(
            f"/project/{project['id']}/approvals/policy/INTERNAL_WRITE",
            json={"autonomy_level": "HUMAN_REQUIRED"},
        )
        pm_id = _user_id(client)
        check = client.post(
            "/internal/approvals/check",
            json={
                "risk_class": "INTERNAL_WRITE",
                "project_id": project["id"],
                "actor_id": pm_id,
                "action_context": {"note": "pre-change"},
            },
        ).json()
        assert check["outcome"] == "blocked_pending_approval"
        request_id = check["request_id"]

        # Change the policy after the request already exists.
        client.put(
            f"/project/{project['id']}/approvals/policy/INTERNAL_WRITE",
            json={"autonomy_level": "SUPERVISED"},
        )

        detail = client.get(f"/projects/{project['id']}/approvals/requests/{request_id}").json()
        assert detail["status"] == "pending"
        assert detail["risk_class"] == "INTERNAL_WRITE"


def _user_id(test_client):
    from tests.tenancy_conftest_shared import user_id_of

    return str(user_id_of(test_client))
