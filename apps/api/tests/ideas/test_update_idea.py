"""Integration test for editing Ideas (feature 006, US1: T014)."""
from tests.ideas.conftest import setup_project


class TestUpdateIdea:
    def test_edit_draft_idea_persists_changes(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "b")
        idea = client.post(
            f"/projects/{project['id']}/ideas", json={"title": "Initial title"}
        ).json()

        resp = client.patch(
            f"/ideas/{idea['id']}",
            json={"title": "Updated title", "description": "Now with details", "tags": ["a", "b"]},
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["title"] == "Updated title"
        assert body["description"] == "Now with details"
        assert body["tags"] == ["a", "b"]

    def test_edit_terminal_state_idea_rejected(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "b2")
        idea = client.post(f"/projects/{project['id']}/ideas", json={"title": "Archive me"}).json()
        client.post(f"/ideas/{idea['id']}/transition", json={"to_state": "ARCHIVED"})

        resp = client.patch(f"/ideas/{idea['id']}", json={"title": "Nope"})
        assert resp.status_code == 409, resp.text
        assert resp.json()["detail"]["error"]["code"] == "idea_state_immutable_fields"
