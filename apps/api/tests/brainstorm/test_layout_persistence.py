"""Layout persistence round-trip across members/sessions (feature 009, US4: T027, SC-001, FR-008)."""
from tests.brainstorm.conftest import setup_project
from tests.tenancy_conftest_shared import new_client_for, seed_project_membership, user_id_of


class TestLayoutPersistence:
    def test_layout_arranged_by_one_member_read_identically_by_another(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "a")

        card_a = client.post(
            f"/projects/{project['id']}/brainstorm/cards",
            json={"position_x": 1, "position_y": 2, "idea": {"mode": "new", "title": "A"}},
        ).json()
        card_b = client.post(
            f"/projects/{project['id']}/brainstorm/cards",
            json={"position_x": 3, "position_y": 4, "idea": {"mode": "new", "title": "B"}},
        ).json()
        client.patch(
            f"/projects/{project['id']}/brainstorm/cards/{card_a['id']}",
            json={"position_x": 10, "position_y": 20},
        )
        edge = client.post(
            f"/projects/{project['id']}/brainstorm/edges",
            json={"from_card_id": card_a["id"], "to_card_id": card_b["id"]},
        ).json()

        member_b = new_client_for(client, sent_emails, "brainstorm-layout-b@example.com")
        seed_project_membership(user_id_of(member_b), project["id"], "MEMBER")

        seen_by_b = member_b.get(f"/projects/{project['id']}/brainstorm/canvas").json()

        positions_by_b = {c["id"]: (c["position_x"], c["position_y"]) for c in seen_by_b["cards"]}
        assert positions_by_b[card_a["id"]] == (10, 20)
        assert positions_by_b[card_b["id"]] == (3, 4)
        assert edge["id"] in [e["id"] for e in seen_by_b["edges"]]

        # A later session (same member) sees the identical layout too.
        again = client.get(f"/projects/{project['id']}/brainstorm/canvas").json()
        positions_again = {c["id"]: (c["position_x"], c["position_y"]) for c in again["cards"]}
        assert positions_again == positions_by_b
