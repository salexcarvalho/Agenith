"""Integration tests for card creation (feature 009, US1: T012, T013)."""
from tests.brainstorm.conftest import setup_project


class TestCreateCard:
    def test_create_card_new_idea(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "a")

        resp = client.post(
            f"/projects/{project['id']}/brainstorm/cards",
            json={
                "position_x": 10,
                "position_y": 20,
                "idea": {"mode": "new", "title": "Faster onboarding"},
            },
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["idea_title"] == "Faster onboarding"
        assert body["idea_state"] == "DRAFT"
        assert body["position_x"] == 10
        assert body["position_y"] == 20

    def test_create_card_existing_idea_no_duplicate(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "b")

        idea = client.post(f"/projects/{project['id']}/ideas", json={"title": "Existing idea"}).json()

        before = client.post(f"/projects/{project['id']}/ideas", json={"title": "sentinel"})
        assert before.status_code == 201

        resp = client.post(
            f"/projects/{project['id']}/brainstorm/cards",
            json={"position_x": 1, "position_y": 2, "idea": {"mode": "existing", "idea_id": idea["id"]}},
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["idea_id"] == idea["id"]

        all_ideas = client.get(f"/projects/{project['id']}/ideas").json()["ideas"]
        titles = [i["title"] for i in all_ideas if i["title"] == "Existing idea"]
        assert len(titles) == 1

    def test_empty_title_rejected_for_new_idea_card(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "c")

        resp = client.post(
            f"/projects/{project['id']}/brainstorm/cards",
            json={"position_x": 0, "position_y": 0, "idea": {"mode": "new", "title": ""}},
        )
        assert resp.status_code == 422, resp.text

    def test_created_card_immediately_appears_on_canvas(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "d")

        created = client.post(
            f"/projects/{project['id']}/brainstorm/cards",
            json={"position_x": 5, "position_y": 5, "idea": {"mode": "new", "title": "Visible card"}},
        ).json()

        canvas = client.get(f"/projects/{project['id']}/brainstorm/canvas").json()
        card_ids = [c["id"] for c in canvas["cards"]]
        assert created["id"] in card_ids
