"""Integration tests for managing Board columns (feature 007, US1: T019/T021)."""
from tests.boards.conftest import setup_project


def _create_board(client, project_id, name="B"):
    return client.post(f"/projects/{project_id}/boards", json={"name": name}).json()


class TestManageColumns:
    def test_rename_reorder_and_set_wip_limit(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "a")
        board = _create_board(client, project["id"])
        columns = board["columns"]

        resp = client.patch(
            f"/boards/{board['id']}/columns",
            json={
                "columns": [
                    {"id": columns[0]["id"], "name": "Renamed Backlog", "wip_limit": 5},
                    {"id": columns[1]["id"], "name": "To Do", "position": "0"},
                ]
            },
        )
        assert resp.status_code == 200, resp.text
        updated = {c["id"]: c for c in resp.json()["columns"]}
        assert updated[columns[0]["id"]]["name"] == "Renamed Backlog"
        assert updated[columns[0]["id"]]["wip_limit"] == 5
        assert updated[columns[1]["id"]]["position"] == "0"

    def test_delete_column_with_tasks_blocked(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "b")
        board = _create_board(client, project["id"])
        column_id = board["columns"][0]["id"]

        client.post(
            f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": "Blocking task"}
        )

        resp = client.delete(f"/boards/{board['id']}/columns/{column_id}")
        assert resp.status_code == 409, resp.text
        assert resp.json()["detail"]["error"]["code"] == "column_has_tasks"
        assert resp.json()["detail"]["error"]["task_count"] == 1

    def test_delete_empty_column_succeeds(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "c")
        board = _create_board(client, project["id"])
        column_id = board["columns"][-1]["id"]

        resp = client.delete(f"/boards/{board['id']}/columns/{column_id}")
        assert resp.status_code == 200, resp.text
