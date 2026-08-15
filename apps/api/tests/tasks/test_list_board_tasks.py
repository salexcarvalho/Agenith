"""Integration tests for GET /boards/{id}/tasks (feature 007, added during
019-mobile-project-work: no existing route let any client list a Board's Tasks — only
single-Task GET existed before this)."""
from tests.tasks.conftest import new_client_for, setup_project_with_board


class TestListBoardTasks:
    def test_lists_tasks_ordered_by_position(self, client, sent_emails):
        _org, _ws, _project, board = setup_project_with_board(client, sent_emails, "list-a")
        column_id = board["columns"][0]["id"]

        client.post(f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": "First"})
        client.post(f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": "Second"})

        resp = client.get(f"/boards/{board['id']}/tasks")
        assert resp.status_code == 200, resp.text
        titles = [t["title"] for t in resp.json()]
        assert titles == ["First", "Second"]

    def test_empty_board_returns_empty_list(self, client, sent_emails):
        _org, _ws, _project, board = setup_project_with_board(client, sent_emails, "list-b")
        resp = client.get(f"/boards/{board['id']}/tasks")
        assert resp.status_code == 200, resp.text
        assert resp.json() == []

    def test_unknown_board_404(self, client, sent_emails):
        setup_project_with_board(client, sent_emails, "list-c")
        resp = client.get("/boards/00000000-0000-0000-0000-000000000000/tasks")
        assert resp.status_code == 404, resp.text

    def test_non_member_cannot_list_board_tasks(self, client, sent_emails):
        _org, _ws, _project, board = setup_project_with_board(client, sent_emails, "list-d")
        column_id = board["columns"][0]["id"]
        client.post(f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": "Secret"})

        outsider = new_client_for(client, sent_emails, "outsider-list-d@example.com")
        resp = outsider.get(f"/boards/{board['id']}/tasks")
        assert resp.status_code == 404, resp.text
