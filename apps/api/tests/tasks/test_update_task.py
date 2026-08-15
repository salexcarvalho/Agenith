"""Integration test for editing Tasks (feature 007, US2: T027)."""
from tests.tasks.conftest import setup_project_with_board


class TestUpdateTask:
    def test_edit_core_attributes_persisted(self, client, sent_emails):
        _org, _ws, _project, board = setup_project_with_board(client, sent_emails, "a")
        column_id = board["columns"][0]["id"]
        task = client.post(
            f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": "Initial"}
        ).json()

        resp = client.patch(
            f"/tasks/{task['id']}",
            json={
                "title": "Updated title",
                "priority": "URGENT",
                "due_date": "2026-09-01",
                "labels": ["backend", "urgent"],
            },
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["title"] == "Updated title"
        assert body["priority"] == "URGENT"
        assert body["due_date"] == "2026-09-01"
        assert body["labels"] == ["backend", "urgent"]
