"""Integration test for Task checklist items (feature 007, US4: T041)."""
from tests.tasks.conftest import setup_project_with_board


class TestChecklist:
    def test_add_and_complete_checklist_item(self, client, sent_emails):
        _org, _ws, _project, board = setup_project_with_board(client, sent_emails, "a")
        column_id = board["columns"][0]["id"]
        task = client.post(
            f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": "Checklist task"}
        ).json()

        add_resp = client.post(f"/tasks/{task['id']}/checklist", json={"text": "Write tests"})
        assert add_resp.status_code == 201, add_resp.text
        item = add_resp.json()
        assert item["completed"] is False

        complete_resp = client.patch(
            f"/tasks/{task['id']}/checklist/{item['id']}", json={"completed": True}
        )
        assert complete_resp.status_code == 200, complete_resp.text
        assert complete_resp.json()["completed"] is True
