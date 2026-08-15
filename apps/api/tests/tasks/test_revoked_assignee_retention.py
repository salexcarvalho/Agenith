"""Integration test: revoking a Task assignee's Project membership retains historical
attribution but blocks further action (feature 007, US2: T029, mirrors 006's precedent)."""
from tests.tasks.conftest import (
    new_client_for,
    seed_project_membership,
    setup_project_with_board,
    user_id_of,
)


class TestRevokedAssigneeRetention:
    def test_task_retains_assignee_attribution_after_revocation(self, client, sent_emails):
        _org, _ws, project, board = setup_project_with_board(client, sent_emails, "a")
        column_id = board["columns"][0]["id"]

        assignee = new_client_for(client, sent_emails, "assignee-a@example.com")
        assignee_id = user_id_of(assignee)
        seed_project_membership(assignee_id, project["id"], "EDITOR")

        task = client.post(
            f"/boards/{board['id']}/tasks",
            json={"column_id": column_id, "title": "Assigned task", "assignee_ids": [str(assignee_id)]},
        ).json()
        assert str(assignee_id) in task["assignee_ids"]

        revoke_resp = client.post(f"/projects/{project['id']}/members/{assignee_id}/revoke")
        assert revoke_resp.status_code == 200, revoke_resp.text

        # Historical attribution retained.
        read = client.get(f"/tasks/{task['id']}")
        assert read.status_code == 200
        assert str(assignee_id) in read.json()["assignee_ids"]

        # The revoked former member can no longer act on it.
        blocked = assignee.patch(f"/tasks/{task['id']}", json={"title": "hijacked"})
        assert blocked.status_code == 404

        # A remaining authorized member may continue editing it.
        cont = client.patch(f"/tasks/{task['id']}", json={"title": "Still editable"})
        assert cont.status_code == 200, cont.text
