"""Integration tests for creating Boards (feature 007, US1: T018)."""
from tests.boards.conftest import setup_project


class TestCreateBoard:
    def test_create_board_returns_default_column_template(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "a")

        resp = client.post(f"/projects/{project['id']}/boards", json={"name": "Sprint Board"})
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["name"] == "Sprint Board"
        names = [c["name"] for c in body["columns"]]
        assert names == ["Backlog", "To Do", "In Progress", "Review", "Done"]
        positions = [c["position"] for c in body["columns"]]
        assert positions == sorted(positions)

    def test_empty_name_rejected(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "b")
        resp = client.post(f"/projects/{project['id']}/boards", json={"name": ""})
        assert resp.status_code == 422, resp.text
