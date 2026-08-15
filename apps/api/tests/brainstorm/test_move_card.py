"""Integration tests for moving/reordering a card (feature 009, US1: T015)."""
from tests.brainstorm.conftest import setup_project


class TestMoveCard:
    def test_move_card_persists_new_position(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "a")
        card = client.post(
            f"/projects/{project['id']}/brainstorm/cards",
            json={"position_x": 0, "position_y": 0, "idea": {"mode": "new", "title": "Movable"}},
        ).json()

        resp = client.patch(
            f"/projects/{project['id']}/brainstorm/cards/{card['id']}",
            json={"position_x": 42, "position_y": 99},
        )
        assert resp.status_code == 200, resp.text
        body = resp.json()
        assert body["position_x"] == 42
        assert body["position_y"] == 99

        canvas = client.get(f"/projects/{project['id']}/brainstorm/canvas").json()
        moved = next(c for c in canvas["cards"] if c["id"] == card["id"])
        assert moved["position_x"] == 42
        assert moved["position_y"] == 99
