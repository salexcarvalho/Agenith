"""Integration tests for edge creation (feature 009, US2: T031, T033)."""
from tests.brainstorm.conftest import setup_project


class TestCreateEdge:
    def test_create_edge_between_two_same_canvas_cards(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "a")
        card_a = client.post(
            f"/projects/{project['id']}/brainstorm/cards",
            json={"position_x": 0, "position_y": 0, "idea": {"mode": "new", "title": "A"}},
        ).json()
        card_b = client.post(
            f"/projects/{project['id']}/brainstorm/cards",
            json={"position_x": 1, "position_y": 1, "idea": {"mode": "new", "title": "B"}},
        ).json()

        resp = client.post(
            f"/projects/{project['id']}/brainstorm/edges",
            json={"from_card_id": card_a["id"], "to_card_id": card_b["id"]},
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["from_card_id"] == card_a["id"]
        assert body["to_card_id"] == card_b["id"]

    def test_self_edge_rejected(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "b")
        card = client.post(
            f"/projects/{project['id']}/brainstorm/cards",
            json={"position_x": 0, "position_y": 0, "idea": {"mode": "new", "title": "Solo"}},
        ).json()

        resp = client.post(
            f"/projects/{project['id']}/brainstorm/edges",
            json={"from_card_id": card["id"], "to_card_id": card["id"]},
        )
        assert resp.status_code == 400, resp.text
        assert resp.json()["detail"]["error"]["code"] == "self_edge"
