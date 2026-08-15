"""Integration test (negative path — tenant isolation): non-member denied Task access
(feature 007, US4: T046, FR-019)."""
from tests.tasks.conftest import new_client_for, setup_project_with_board


class TestTaskTenantIsolation:
    def test_non_member_denied_checklist_comment_dependency_history(self, client, sent_emails):
        _org, _ws, _project, board = setup_project_with_board(client, sent_emails, "a")
        column_id = board["columns"][0]["id"]
        task = client.post(
            f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": "T"}
        ).json()
        other_task = client.post(
            f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": "Other"}
        ).json()

        outsider = new_client_for(client, sent_emails, "outsider-a@example.com")

        assert outsider.post(f"/tasks/{task['id']}/checklist", json={"text": "x"}).status_code == 404
        assert outsider.post(f"/tasks/{task['id']}/comments", json={"body": "x"}).status_code == 404
        assert (
            outsider.post(
                f"/tasks/{task['id']}/dependencies", json={"blocked_task_id": other_task["id"]}
            ).status_code
            == 404
        )
        assert outsider.get(f"/tasks/{task['id']}/activity").status_code == 404
        assert outsider.get(f"/tasks/{task['id']}").status_code == 404
