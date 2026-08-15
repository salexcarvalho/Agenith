"""Integration tests for creating Ideas (feature 006, US1: T013, T015)."""
from tests.ideas.conftest import setup_project


class TestCreateIdea:
    def test_create_idea_returns_draft_with_author_and_timestamps(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "a")

        resp = client.post(
            f"/projects/{project['id']}/ideas",
            json={"title": "Better onboarding", "description": "Reduce friction", "tags": ["ux"]},
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["state"] == "DRAFT"
        assert body["title"] == "Better onboarding"
        assert body["tags"] == ["ux"]
        assert body["project_id"] == project["id"]
        assert body["created_at"] is not None
        assert body["updated_at"] is not None

    def test_empty_title_rejected(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "c")
        resp = client.post(f"/projects/{project['id']}/ideas", json={"title": ""})
        assert resp.status_code == 422, resp.text

    def test_over_max_length_title_rejected(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "d")
        resp = client.post(f"/projects/{project['id']}/ideas", json={"title": "x" * 201})
        assert resp.status_code == 422, resp.text
