"""Feature 033 US3 — opt-in auto-move under 013 (T017)."""
from tests.integrations.github.conftest import (
    new_client_for,
    seed_project_membership,
    setup_project_with_task,
    user_id_of,
)
from tests.integrations.github.test_webhook_mirror import (
    _closed_issue_payload,
    _deliver,
    _linked_task,
)


def _last_column(client, board_id):
    board = client.get(f"/boards/{board_id}").json()
    return max(board["columns"], key=lambda c: c["position"])


def _enable_auto_move(client, project_id, column_id):
    resp = client.put(
        f"/projects/{project_id}/github/sync-settings",
        json={"auto_move_on_issue_close": True, "target_column_id": column_id},
    )
    assert resp.status_code == 200, resp.text


class TestAutoMove:
    def test_default_off_nothing_moves(self, client, sent_emails, monkeypatch):
        org, _, task = _linked_task(client, sent_emails, monkeypatch, "am-off")
        before = client.get(f"/tasks/{task['id']}").json()["column_id"]
        _deliver(client, org["id"], "issues", _closed_issue_payload())
        assert client.get(f"/tasks/{task['id']}").json()["column_id"] == before

    def test_auto_policy_moves_task(self, client, sent_emails, monkeypatch):
        org, project, task = _linked_task(client, sent_emails, monkeypatch, "am-auto")
        client.put(
            f"/project/{project['id']}/approvals/policy/INTERNAL_WRITE",
            json={"autonomy_level": "AUTO"},
        )
        target = _last_column(client, task["board_id"])
        _enable_auto_move(client, project["id"], target["id"])

        _deliver(client, org["id"], "issues", _closed_issue_payload())

        detail = client.get(f"/tasks/{task['id']}").json()
        assert detail["column_id"] == target["id"]
        mirror = client.get(f"/tasks/{task['id']}/integrations/github/mirror").json()
        assert mirror["refs"][0]["diverged"] is False

    def test_human_required_blocks_until_approved(self, client, sent_emails, monkeypatch):
        org, project, task = _linked_task(client, sent_emails, monkeypatch, "am-block")
        target = _last_column(client, task["board_id"])
        _enable_auto_move(client, project["id"], target["id"])
        before = client.get(f"/tasks/{task['id']}").json()["column_id"]

        _deliver(client, org["id"], "issues", _closed_issue_payload())
        assert client.get(f"/tasks/{task['id']}").json()["column_id"] == before  # zero moves

        listed = client.get(f"/projects/{project['id']}/approvals/requests").json()
        pending = [
            r for r in listed
            if r["risk_class"] == "INTERNAL_WRITE" and r["status"] == "pending"
        ]
        assert len(pending) == 1

        approver = new_client_for(client, sent_emails, "am-approver@example.com")
        seed_project_membership(user_id_of(approver), project["id"], role="MEMBER", approver=True)
        decided = approver.post(
            f"/projects/{project['id']}/approvals/requests/{pending[0]['id']}/decisions",
            json={"decision": "approve", "rationale": "Automação revisada."},
        )
        assert decided.status_code in (200, 201), decided.text

        # poll-on-read re-drive: mirror read applies the approved move
        client.get(f"/tasks/{task['id']}/integrations/github/mirror")
        assert client.get(f"/tasks/{task['id']}").json()["column_id"] == target["id"]

    def test_invalid_target_column_rejected(self, client, sent_emails, monkeypatch):
        org, project, task = _linked_task(client, sent_emails, monkeypatch, "am-invalid")
        resp = client.put(
            f"/projects/{project['id']}/github/sync-settings",
            json={
                "auto_move_on_issue_close": True,
                "target_column_id": "00000000-0000-0000-0000-000000000099",
            },
        )
        assert resp.status_code == 400
        assert resp.json()["detail"]["error"]["code"] == "invalid_target_column"
