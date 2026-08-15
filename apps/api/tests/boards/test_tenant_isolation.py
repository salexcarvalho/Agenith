"""Integration test (negative path — tenant isolation): non-member denied Board access
(feature 007, US1: T022, FR-019)."""
from tests.boards.conftest import new_client_for, setup_project


class TestBoardTenantIsolation:
    def test_non_member_cannot_create_board(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "a")

        outsider = new_client_for(client, sent_emails, "outsider-a@example.com")
        resp = outsider.post(f"/projects/{project['id']}/boards", json={"name": "Sneaky"})
        assert resp.status_code == 404, resp.text

    def test_non_member_cannot_list_boards(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "b")
        client.post(f"/projects/{project['id']}/boards", json={"name": "Real Board"})

        outsider = new_client_for(client, sent_emails, "outsider-b@example.com")
        resp = outsider.get(f"/projects/{project['id']}/boards")
        assert resp.status_code == 404, resp.text
