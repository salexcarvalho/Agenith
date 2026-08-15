"""Integration tests for moving/reordering Tasks (feature 007, US3: T034/T035)."""
from tests.tasks.conftest import setup_project_with_board


class TestMoveTask:
    def test_move_task_to_different_column(self, client, sent_emails):
        _org, _ws, _project, board = setup_project_with_board(client, sent_emails, "a")
        backlog_id = board["columns"][0]["id"]
        todo_id = board["columns"][1]["id"]
        task = client.post(
            f"/boards/{board['id']}/tasks", json={"column_id": backlog_id, "title": "Movable"}
        ).json()

        resp = client.post(
            f"/tasks/{task['id']}/move", json={"column_id": todo_id, "position": "m"}
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["column_id"] == todo_id
        assert body["position"] == "m"

    def test_reorder_tasks_within_column_persists_new_order(self, client, sent_emails):
        _org, _ws, _project, board = setup_project_with_board(client, sent_emails, "b")
        column_id = board["columns"][0]["id"]
        first = client.post(
            f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": "First"}
        ).json()
        second = client.post(
            f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": "Second"}
        ).json()
        assert first["position"] < second["position"]

        # Move `second` to sort before `first`.
        resp = client.post(
            f"/tasks/{second['id']}/move", json={"column_id": column_id, "position": "0"}
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["position"] < first["position"]
