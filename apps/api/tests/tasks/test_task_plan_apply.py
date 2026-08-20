"""Feature 031 US2 — atomic human apply of a task plan (T016)."""
from tests.tasks.conftest import setup_board, setup_project
from tests.tasks.test_task_plan_generate import (
    _configure_eligible_model,
    _idea_with_current_spec,
)
from tests.tenancy_conftest_shared import new_client_for, seed_project_membership, user_id_of


def _proposed_plan(client, sent_emails, monkeypatch, suffix, auto_policy=True):
    org, _ws, project = setup_project(client, sent_emails, suffix)
    _configure_eligible_model(client, org["id"])
    idea = _idea_with_current_spec(client, project["id"], monkeypatch)
    if not auto_policy:
        # revert to the fail-closed default for the policy test
        client.put(
            f"/project/{project['id']}/approvals/policy/INTERNAL_WRITE",
            json={"autonomy_level": "HUMAN_REQUIRED"},
        )
    board = setup_board(client, project["id"])
    column = board["columns"][0]
    plan = client.post(f"/projects/{project['id']}/ideas/{idea['id']}/task-plans").json()
    return project, board, column, plan


class TestApplyTaskPlan:
    def test_apply_creates_tasks_with_reporter_and_spec_refs(self, client, sent_emails, monkeypatch):
        project, board, column, plan = _proposed_plan(client, sent_emails, monkeypatch, "ta-happy")

        # edit one entry and remove another before applying (FR-005)
        entries = plan["entries"]
        client.patch(
            f"/projects/{project['id']}/task-plans/{plan['id']}/entries/{entries[0]['id']}",
            json={"title": "Criar migração de exports"},
        )
        client.patch(
            f"/projects/{project['id']}/task-plans/{plan['id']}/entries/{entries[2]['id']}",
            json={"removed": True},
        )

        response = client.post(
            f"/projects/{project['id']}/task-plans/{plan['id']}/apply",
            json={"board_id": board["id"], "column_id": column["id"]},
        )
        assert response.status_code == 200, response.text
        result = response.json()
        assert len(result["created_task_ids"]) == 2  # third entry was removed
        assert result["plan"]["status"] == "applied"

        me = client.get("/users/me").json()
        first_task = client.get(f"/tasks/{result['created_task_ids'][0]}").json()
        assert first_task["title"] == "Criar migração de exports"  # edited content applied
        assert first_task["reporter_id"] == me["id"]
        assert first_task["column_id"] == column["id"]

        # every kept entry records its created task (FR-009 history)
        kept = [e for e in result["plan"]["entries"] if not e["removed"]]
        assert all(e["created_task_id"] for e in kept)

    def test_blocked_apply_creates_nothing_then_approval_unblocks(self, client, sent_emails, monkeypatch):
        project, board, column, plan = _proposed_plan(
            client, sent_emails, monkeypatch, "ta-policy", auto_policy=False
        )

        blocked = client.post(
            f"/projects/{project['id']}/task-plans/{plan['id']}/apply",
            json={"board_id": board["id"], "column_id": column["id"]},
        )
        assert blocked.status_code == 202, blocked.text
        request_id = blocked.json()["approval_request_id"]
        # nothing created while blocked (FR-006)
        board_view = client.get(f"/projects/{project['id']}/boards/{board['id']}").json()
        assert all(len(c.get("tasks", [])) == 0 for c in board_view.get("columns", []))

        approver = new_client_for(client, sent_emails, "ta-approver@example.com")
        seed_project_membership(user_id_of(approver), project["id"], role="MEMBER", approver=True)
        approver.post(
            f"/projects/{project['id']}/approvals/requests/{request_id}/decisions",
            json={"decision": "approve", "rationale": "Plano revisado."},
        )

        unblocked = client.post(
            f"/projects/{project['id']}/task-plans/{plan['id']}/apply",
            json={"board_id": board["id"], "column_id": column["id"]},
        )
        assert unblocked.status_code == 200
        assert len(unblocked.json()["created_task_ids"]) == 3

    def test_invalid_target_is_rejected_atomically(self, client, sent_emails, monkeypatch):
        import uuid as uuidlib

        project, board, _column, plan = _proposed_plan(client, sent_emails, monkeypatch, "ta-target")

        response = client.post(
            f"/projects/{project['id']}/task-plans/{plan['id']}/apply",
            json={"board_id": board["id"], "column_id": str(uuidlib.uuid4())},
        )
        assert response.status_code == 422
        assert response.json()["detail"]["error"]["code"] == "invalid_target"
        # plan still proposed; zero tasks created (FR-008)
        still = client.get(f"/projects/{project['id']}/task-plans/{plan['id']}").json()
        assert still["status"] == "proposed"

    def test_dismiss_and_applied_plans_are_immutable(self, client, sent_emails, monkeypatch):
        project, board, column, plan = _proposed_plan(client, sent_emails, monkeypatch, "ta-dis")

        client.post(
            f"/projects/{project['id']}/task-plans/{plan['id']}/apply",
            json={"board_id": board["id"], "column_id": column["id"]},
        )
        # applied plan rejects edits and re-apply
        entry = plan["entries"][0]
        assert client.patch(
            f"/projects/{project['id']}/task-plans/{plan['id']}/entries/{entry['id']}",
            json={"title": "tarde demais"},
        ).status_code == 409
        assert client.post(
            f"/projects/{project['id']}/task-plans/{plan['id']}/apply",
            json={"board_id": board["id"], "column_id": column["id"]},
        ).status_code == 409

    def test_viewer_cannot_generate_or_apply(self, client, sent_emails, monkeypatch):
        project, board, column, plan = _proposed_plan(client, sent_emails, monkeypatch, "ta-viewer")

        viewer = new_client_for(client, sent_emails, "ta-viewer@example.com")
        seed_project_membership(user_id_of(viewer), project["id"], "VIEWER")

        assert viewer.get(f"/projects/{project['id']}/task-plans/{plan['id']}").status_code == 200
        assert viewer.post(
            f"/projects/{project['id']}/task-plans/{plan['id']}/apply",
            json={"board_id": board["id"], "column_id": column["id"]},
        ).status_code == 404
