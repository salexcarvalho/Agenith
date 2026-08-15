"""Integration tests for GET /boards/{id} (feature 007, added during 019-mobile-project-work:
Web/mobile clients both need to read a Board's columns after creation — POST was the only route
returning them before this)."""
from tests.boards.conftest import new_client_for, setup_project


class TestGetBoard:
    def test_returns_board_with_columns(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "get-a")
        created = client.post(f"/projects/{project['id']}/boards", json={"name": "Sprint Board"}).json()

        resp = client.get(f"/boards/{created['id']}")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["id"] == created["id"]
        assert body["name"] == "Sprint Board"
        assert [c["name"] for c in body["columns"]] == ["Backlog", "To Do", "In Progress", "Review", "Done"]

    def test_unknown_board_404(self, client, sent_emails):
        setup_project(client, sent_emails, "get-b")
        resp = client.get("/boards/00000000-0000-0000-0000-000000000000")
        assert resp.status_code == 404, resp.text

    def test_non_member_cannot_get_board(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "get-c")
        created = client.post(f"/projects/{project['id']}/boards", json={"name": "Real Board"}).json()

        outsider = new_client_for(client, sent_emails, "outsider-get-c@example.com")
        resp = outsider.get(f"/boards/{created['id']}")
        assert resp.status_code == 404, resp.text
