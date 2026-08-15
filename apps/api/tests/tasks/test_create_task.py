"""Integration tests for creating Tasks (feature 007, US2: T026/T028/T030)."""
from tests.tasks.conftest import setup_project_with_board


class TestCreateTask:
    def test_create_task_records_reporter_and_timestamps(self, client, sent_emails):
        _org, _ws, project, board = setup_project_with_board(client, sent_emails, "a")
        column_id = board["columns"][0]["id"]

        resp = client.post(
            f"/boards/{board['id']}/tasks",
            json={"column_id": column_id, "title": "Ship the thing", "priority": "HIGH"},
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["column_id"] == column_id
        assert body["board_id"] == board["id"]
        assert body["project_id"] == project["id"]
        assert body["priority"] == "HIGH"
        assert body["reporter_id"] is not None
        assert body["created_at"] is not None
        assert body["updated_at"] is not None

    def test_empty_title_rejected(self, client, sent_emails):
        _org, _ws, _project, board = setup_project_with_board(client, sent_emails, "b")
        column_id = board["columns"][0]["id"]
        resp = client.post(
            f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": ""}
        )
        assert resp.status_code == 422, resp.text

    def test_over_max_length_title_rejected(self, client, sent_emails):
        _org, _ws, _project, board = setup_project_with_board(client, sent_emails, "c")
        column_id = board["columns"][0]["id"]
        resp = client.post(
            f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": "x" * 201}
        )
        assert resp.status_code == 422, resp.text

    def test_every_task_has_an_identifiable_human_reporter(self, client, sent_emails):
        """SC-005: no code path exists to create a Task without an authenticated reporter."""
        _org, _ws, _project, board = setup_project_with_board(client, sent_emails, "d")
        column_id = board["columns"][0]["id"]
        resp = client.post(
            f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": "Reported task"}
        )
        assert resp.status_code == 201
        assert resp.json()["reporter_id"]

        # No unauthenticated route exists for Task creation — the same endpoint denies
        # an unauthenticated caller entirely (401/403/404, never a Task without a reporter).
        anon = client.__class__(client.app, base_url=client.base_url)
        anon_resp = anon.post(
            f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": "Anonymous"}
        )
        assert anon_resp.status_code == 401
