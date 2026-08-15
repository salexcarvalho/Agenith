"""Cross-Project rejection tests (feature 009, US1/US2: T014, T032, FR-003, FR-007, SC-002)."""
from tests.brainstorm.conftest import setup_project


def _second_project(client, suffix: str):
    org = client.post("/organizations", json={"name": f"OtherOrg-{suffix}"}).json()
    ws = client.post("/workspaces", json={"organization_id": org["id"], "name": "WS2"}).json()
    return client.post(
        "/projects", json={"workspace_id": ws["id"], "name": "P2", "visibility": "WORKSPACE"}
    ).json()


class TestCrossProjectIsolation:
    def test_card_referencing_idea_from_different_project_rejected(self, client, sent_emails):
        _org, _ws, project_a = setup_project(client, sent_emails, "a")
        idea_a = client.post(f"/projects/{project_a['id']}/ideas", json={"title": "Idea in A"}).json()

        project_b = _second_project(client, "a")

        resp = client.post(
            f"/projects/{project_b['id']}/brainstorm/cards",
            json={"position_x": 0, "position_y": 0, "idea": {"mode": "existing", "idea_id": idea_a["id"]}},
        )
        assert resp.status_code == 400, resp.text
        assert resp.json()["detail"]["error"]["code"] == "cross_project_idea_link"

    def test_edge_between_cards_from_different_projects_rejected(self, client, sent_emails):
        _org, _ws, project_a = setup_project(client, sent_emails, "c")
        card_a = client.post(
            f"/projects/{project_a['id']}/brainstorm/cards",
            json={"position_x": 0, "position_y": 0, "idea": {"mode": "new", "title": "A card"}},
        ).json()

        project_b = _second_project(client, "c")
        card_b = client.post(
            f"/projects/{project_b['id']}/brainstorm/cards",
            json={"position_x": 0, "position_y": 0, "idea": {"mode": "new", "title": "B card"}},
        ).json()

        resp = client.post(
            f"/projects/{project_b['id']}/brainstorm/edges",
            json={"from_card_id": card_a["id"], "to_card_id": card_b["id"]},
        )
        assert resp.status_code == 400, resp.text
        assert resp.json()["detail"]["error"]["code"] == "cross_project_edge"
