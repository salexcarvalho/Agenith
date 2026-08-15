"""Integration test: two Boards in the same Project are independent (feature 007, US1: T020, SC-001)."""
from tests.boards.conftest import setup_project


class TestMultiBoardIsolation:
    def test_tasks_in_one_board_never_appear_in_another(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "a")

        board_a = client.post(f"/projects/{project['id']}/boards", json={"name": "Board A"}).json()
        board_b = client.post(f"/projects/{project['id']}/boards", json={"name": "Board B"}).json()
        assert board_a["id"] != board_b["id"]

        column_a = board_a["columns"][0]["id"]
        task = client.post(
            f"/boards/{board_a['id']}/tasks", json={"column_id": column_a, "title": "A-only task"}
        ).json()

        assert task["board_id"] == board_a["id"]

        boards = client.get(f"/projects/{project['id']}/boards").json()["boards"]
        assert {b["id"] for b in boards} == {board_a["id"], board_b["id"]}

        # Deleting Board B's (empty) columns never touches Board A's Task.
        for col in board_b["columns"]:
            resp = client.delete(f"/boards/{board_b['id']}/columns/{col['id']}")
            assert resp.status_code == 200

        still_there = client.get(f"/tasks/{task['id']}")
        assert still_there.status_code == 200
        assert still_there.json()["board_id"] == board_a["id"]
