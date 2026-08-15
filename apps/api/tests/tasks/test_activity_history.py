"""Integration test for merged Task activity history (feature 007, US4: T045, FR-013)."""
from tests.tasks.conftest import setup_project_with_board


class TestActivityHistory:
    def test_freshly_created_task_returns_exactly_one_created_entry(self, client, sent_emails):
        _org, _ws, _project, board = setup_project_with_board(client, sent_emails, "a")
        column_id = board["columns"][0]["id"]
        task = client.post(
            f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": "T"}
        ).json()

        events = client.get(f"/tasks/{task['id']}/activity").json()["events"]
        assert len(events) == 1
        assert events[0]["type"] == "created"

    def test_merges_moves_checklist_comments_and_dependencies_chronologically(
        self, client, sent_emails
    ):
        _org, _ws, _project, board = setup_project_with_board(client, sent_emails, "b")
        backlog_id = board["columns"][0]["id"]
        todo_id = board["columns"][1]["id"]

        task = client.post(
            f"/boards/{board['id']}/tasks", json={"column_id": backlog_id, "title": "T"}
        ).json()
        other_task = client.post(
            f"/boards/{board['id']}/tasks", json={"column_id": backlog_id, "title": "Other"}
        ).json()

        client.post(f"/tasks/{task['id']}/move", json={"column_id": todo_id, "position": "m"})
        client.post(f"/tasks/{task['id']}/checklist", json={"text": "Step 1"})
        client.post(f"/tasks/{task['id']}/comments", json={"body": "note"})
        client.post(
            f"/tasks/{task['id']}/dependencies", json={"blocked_task_id": other_task["id"]}
        )

        events = client.get(f"/tasks/{task['id']}/activity").json()["events"]
        types = {e["type"] for e in events}
        assert types == {"created", "moved", "checklist", "comment", "dependency"}

        timestamps = [e["timestamp"] for e in events]
        assert timestamps == sorted(timestamps)
