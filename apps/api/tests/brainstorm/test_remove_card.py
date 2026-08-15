"""Integration tests for card removal (feature 009, US1: T016, FR-005 no cascade to Idea)."""
from tests.brainstorm.conftest import setup_project


class TestRemoveCard:
    def test_remove_card_leaves_idea_unaffected(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "a")
        card = client.post(
            f"/projects/{project['id']}/brainstorm/cards",
            json={"position_x": 0, "position_y": 0, "idea": {"mode": "new", "title": "Removable"}},
        ).json()

        resp = client.delete(f"/projects/{project['id']}/brainstorm/cards/{card['id']}")
        assert resp.status_code == 204, resp.text

        canvas = client.get(f"/projects/{project['id']}/brainstorm/canvas").json()
        assert card["id"] not in [c["id"] for c in canvas["cards"]]

        idea = client.get(f"/ideas/{card['idea_id']}")
        assert idea.status_code == 200
        assert idea.json()["state"] == "DRAFT"

    def test_remove_card_also_removes_its_edges(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "b")
        card_a = client.post(
            f"/projects/{project['id']}/brainstorm/cards",
            json={"position_x": 0, "position_y": 0, "idea": {"mode": "new", "title": "A"}},
        ).json()
        card_b = client.post(
            f"/projects/{project['id']}/brainstorm/cards",
            json={"position_x": 1, "position_y": 1, "idea": {"mode": "new", "title": "B"}},
        ).json()
        edge = client.post(
            f"/projects/{project['id']}/brainstorm/edges",
            json={"from_card_id": card_a["id"], "to_card_id": card_b["id"]},
        ).json()

        resp = client.delete(f"/projects/{project['id']}/brainstorm/cards/{card_a['id']}")
        assert resp.status_code == 204, resp.text

        canvas = client.get(f"/projects/{project['id']}/brainstorm/canvas").json()
        assert edge["id"] not in [e["id"] for e in canvas["edges"]]
