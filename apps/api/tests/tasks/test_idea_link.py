"""Integration tests for Task-Idea linking (feature 007, US5: T052/T053, FR-014)."""
from tests.tasks.conftest import setup_project_with_board


class TestIdeaLink:
    def test_link_task_to_same_project_idea_visible(self, client, sent_emails):
        _org, _ws, project, board = setup_project_with_board(client, sent_emails, "a")
        column_id = board["columns"][0]["id"]

        idea = client.post(f"/projects/{project['id']}/ideas", json={"title": "Origin idea"}).json()

        resp = client.post(
            f"/boards/{board['id']}/tasks",
            json={"column_id": column_id, "title": "From idea", "idea_id": idea["id"]},
        )
        assert resp.status_code == 201, resp.text
        assert resp.json()["idea_id"] == idea["id"]

    def test_cross_project_idea_link_rejected(self, client, sent_emails):
        _org, _ws, _project, board = setup_project_with_board(client, sent_emails, "b")
        column_id = board["columns"][0]["id"]

        other_org = client.post("/organizations", json={"name": "OtherOrg-b"}).json()
        other_ws = client.post(
            "/workspaces", json={"organization_id": other_org["id"], "name": "WS2"}
        ).json()
        other_project = client.post(
            "/projects", json={"workspace_id": other_ws["id"], "name": "P2", "visibility": "WORKSPACE"}
        ).json()
        other_idea = client.post(
            f"/projects/{other_project['id']}/ideas", json={"title": "Other project idea"}
        ).json()

        resp = client.post(
            f"/boards/{board['id']}/tasks",
            json={"column_id": column_id, "title": "Cross link", "idea_id": other_idea["id"]},
        )
        assert resp.status_code == 409, resp.text
        assert resp.json()["detail"]["error"]["code"] == "cross_project_idea_link"
