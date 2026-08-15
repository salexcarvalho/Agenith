"""Integration test for edge removal (feature 009, US2: T034)."""
from tests.brainstorm.conftest import setup_project


class TestRemoveEdge:
    def test_remove_edge_no_longer_in_canvas(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "a")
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

        resp = client.delete(f"/projects/{project['id']}/brainstorm/edges/{edge['id']}")
        assert resp.status_code == 204, resp.text

        canvas = client.get(f"/projects/{project['id']}/brainstorm/canvas").json()
        assert edge["id"] not in [e["id"] for e in canvas["edges"]]
