"""Integration tests for brainstorm lanes (feature 028).

Covers lane CRUD, card-to-lane assignment, ordering, and the RBAC/non-enumeration
discipline inherited from feature 009 (404 for missing membership OR capability).
"""
import uuid

from tests.brainstorm.conftest import setup_project
from tests.tenancy_conftest_shared import new_client_for, seed_project_membership, user_id_of


def _create_card(client, project_id: str, title: str = "Idea", x: float = 0, y: float = 0):
    resp = client.post(
        f"/projects/{project_id}/brainstorm/cards",
        json={
            "position_x": x,
            "position_y": y,
            "idea": {"mode": "new", "title": title},
        },
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


def _create_lane(client, project_id: str, name: str):
    resp = client.post(f"/projects/{project_id}/brainstorm/lanes", json={"name": name})
    assert resp.status_code == 201, resp.text
    return resp.json()


class TestCreateLane:
    def test_create_lane_returns_201_with_position(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "a")

        lane = _create_lane(client, project["id"], "Backlog")

        assert lane["name"] == "Backlog"
        assert lane["canvas_id"] is not None
        assert lane["position"] is not None

    def test_created_lane_appears_on_canvas(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "b")

        lane = _create_lane(client, project["id"], "In Progress")

        canvas = client.get(f"/projects/{project['id']}/brainstorm/canvas").json()
        lane_ids = [l["id"] for l in canvas["lanes"]]
        assert lane["id"] in lane_ids

    def test_empty_name_rejected(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "c")

        resp = client.post(f"/projects/{project['id']}/brainstorm/lanes", json={"name": ""})
        assert resp.status_code == 422, resp.text

    def test_viewer_cannot_create_lane_gets_404(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "d")

        viewer = new_client_for(client, sent_emails, "brainstorm-viewer-d@example.com")
        seed_project_membership(user_id_of(viewer), project["id"], "VIEWER")

        resp = viewer.post(f"/projects/{project['id']}/brainstorm/lanes", json={"name": "Nope"})
        assert resp.status_code == 404, resp.text

    def test_non_member_cannot_create_lane_gets_404(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "e")

        outsider = new_client_for(client, sent_emails, "brainstorm-outsider-e@example.com")
        resp = outsider.post(f"/projects/{project['id']}/brainstorm/lanes", json={"name": "Nope"})
        assert resp.status_code == 404, resp.text


class TestRenameLane:
    def test_rename_lane_updates_name(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "a")
        lane = _create_lane(client, project["id"], "Backlog")

        resp = client.patch(
            f"/projects/{project['id']}/brainstorm/lanes/{lane['id']}", json={"name": "Todo"}
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["name"] == "Todo"

    def test_reorder_lane_via_position(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "b")
        first = _create_lane(client, project["id"], "First")
        _create_lane(client, project["id"], "Second")

        resp = client.patch(
            f"/projects/{project['id']}/brainstorm/lanes/{first['id']}",
            json={"position": "a"},
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["position"] == "a"

    def test_rename_lane_in_other_canvas_returns_404(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "c")
        lane = _create_lane(client, project["id"], "Backlog")

        # A lane from a different project/canvas must not be reachable.
        _org2, _ws2, other = setup_project(client, sent_emails, "c2")
        resp = client.patch(
            f"/projects/{other['id']}/brainstorm/lanes/{lane['id']}", json={"name": "Nope"}
        )
        assert resp.status_code == 404, resp.text

    def test_rename_unknown_lane_returns_404(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "d")

        resp = client.patch(
            f"/projects/{project['id']}/brainstorm/lanes/{uuid.uuid4()}", json={"name": "Nope"}
        )
        assert resp.status_code == 404, resp.text

    def test_viewer_cannot_rename_lane_gets_404(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "e")
        lane = _create_lane(client, project["id"], "Backlog")

        viewer = new_client_for(client, sent_emails, "brainstorm-viewer-e@example.com")
        seed_project_membership(user_id_of(viewer), project["id"], "VIEWER")

        resp = viewer.patch(
            f"/projects/{project['id']}/brainstorm/lanes/{lane['id']}", json={"name": "Nope"}
        )
        assert resp.status_code == 404, resp.text


class TestDeleteLane:
    def test_delete_empty_lane_succeeds(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "a")
        lane = _create_lane(client, project["id"], "Backlog")

        resp = client.delete(f"/projects/{project['id']}/brainstorm/lanes/{lane['id']}")
        assert resp.status_code == 204, resp.text

        canvas = client.get(f"/projects/{project['id']}/brainstorm/canvas").json()
        lane_ids = [l["id"] for l in canvas["lanes"]]
        assert lane["id"] not in lane_ids

    def test_delete_lane_with_cards_blocked_409(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "b")
        lane = _create_lane(client, project["id"], "Backlog")
        card = _create_card(client, project["id"], "Sticky")
        client.patch(
            f"/projects/{project['id']}/brainstorm/cards/{card['id']}/lane",
            json={"lane_id": lane["id"]},
        )

        resp = client.delete(f"/projects/{project['id']}/brainstorm/lanes/{lane['id']}")
        assert resp.status_code == 409, resp.text
        assert resp.json()["detail"]["error"]["code"] == "lane_has_cards"
        assert resp.json()["detail"]["error"]["card_count"] == 1

    def test_delete_unknown_lane_returns_404(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "c")

        resp = client.delete(f"/projects/{project['id']}/brainstorm/lanes/{uuid.uuid4()}")
        assert resp.status_code == 404, resp.text

    def test_delete_lane_in_other_canvas_returns_404(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "d")
        lane = _create_lane(client, project["id"], "Backlog")

        _org2, _ws2, other = setup_project(client, sent_emails, "d2")
        resp = client.delete(f"/projects/{other['id']}/brainstorm/lanes/{lane['id']}")
        assert resp.status_code == 404, resp.text

    def test_viewer_cannot_delete_lane_gets_404(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "e")
        lane = _create_lane(client, project["id"], "Backlog")

        viewer = new_client_for(client, sent_emails, "brainstorm-viewer-e@example.com")
        seed_project_membership(user_id_of(viewer), project["id"], "VIEWER")

        resp = viewer.delete(f"/projects/{project['id']}/brainstorm/lanes/{lane['id']}")
        assert resp.status_code == 404, resp.text


class TestAssignCardLane:
    def test_assign_card_to_lane(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "a")
        lane = _create_lane(client, project["id"], "Backlog")
        card = _create_card(client, project["id"], "Sticky")

        resp = client.patch(
            f"/projects/{project['id']}/brainstorm/cards/{card['id']}/lane",
            json={"lane_id": lane["id"]},
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["lane_id"] == lane["id"]

        canvas = client.get(f"/projects/{project['id']}/brainstorm/canvas").json()
        canvas_card = next(c for c in canvas["cards"] if c["id"] == card["id"])
        assert canvas_card["lane_id"] == lane["id"]

    def test_unassign_card_sets_lane_null(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "b")
        lane = _create_lane(client, project["id"], "Backlog")
        card = _create_card(client, project["id"], "Sticky")
        client.patch(
            f"/projects/{project['id']}/brainstorm/cards/{card['id']}/lane",
            json={"lane_id": lane["id"]},
        )

        resp = client.patch(
            f"/projects/{project['id']}/brainstorm/cards/{card['id']}/lane",
            json={"lane_id": None},
        )
        assert resp.status_code == 200, resp.text
        assert resp.json()["lane_id"] is None

    def test_assign_card_to_unknown_lane_returns_404(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "c")
        card = _create_card(client, project["id"], "Sticky")

        resp = client.patch(
            f"/projects/{project['id']}/brainstorm/cards/{card['id']}/lane",
            json={"lane_id": str(uuid.uuid4())},
        )
        assert resp.status_code == 404, resp.text

    def test_assign_unknown_card_returns_404(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "d")
        lane = _create_lane(client, project["id"], "Backlog")

        resp = client.patch(
            f"/projects/{project['id']}/brainstorm/cards/{uuid.uuid4()}/lane",
            json={"lane_id": lane["id"]},
        )
        assert resp.status_code == 404, resp.text

    def test_assign_card_to_lane_in_other_project_returns_404(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "e")
        card = _create_card(client, project["id"], "Sticky")

        _org2, _ws2, other = setup_project(client, sent_emails, "e2")
        lane = _create_lane(client, other["id"], "Backlog")

        resp = client.patch(
            f"/projects/{project['id']}/brainstorm/cards/{card['id']}/lane",
            json={"lane_id": lane["id"]},
        )
        assert resp.status_code == 404, resp.text

    def test_viewer_cannot_assign_card_gets_404(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "f")
        lane = _create_lane(client, project["id"], "Backlog")
        card = _create_card(client, project["id"], "Sticky")

        viewer = new_client_for(client, sent_emails, "brainstorm-viewer-f@example.com")
        seed_project_membership(user_id_of(viewer), project["id"], "VIEWER")

        resp = viewer.patch(
            f"/projects/{project['id']}/brainstorm/cards/{card['id']}/lane",
            json={"lane_id": lane["id"]},
        )
        assert resp.status_code == 404, resp.text


class TestCanvasLanesAdditive:
    def test_new_canvas_has_empty_lanes(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "a")

        body = client.get(f"/projects/{project['id']}/brainstorm/canvas").json()
        assert body["lanes"] == []
