"""Integration tests for canvas retrieval (feature 009, US1: T011)."""
from tests.brainstorm.conftest import setup_project


class TestGetCanvas:
    def test_first_access_auto_creates_empty_canvas(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "a")

        resp = client.get(f"/projects/{project['id']}/brainstorm/canvas")
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["cards"] == []
        assert body["edges"] == []
        assert body["canvas_id"] is not None

    def test_second_access_returns_same_canvas(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "b")

        first = client.get(f"/projects/{project['id']}/brainstorm/canvas").json()
        second = client.get(f"/projects/{project['id']}/brainstorm/canvas").json()
        assert first["canvas_id"] == second["canvas_id"]
