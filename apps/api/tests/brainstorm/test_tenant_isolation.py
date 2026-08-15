"""Non-enumeration / tenant isolation tests (feature 009: T017, FR-016).

A user with no Project membership gets 404 on every canvas-scoped endpoint, whether the
Project/canvas/card/edge exists or not. A Project member who lacks the specific
brainstorm capability (e.g. a VIEWER attempting to create a card) also gets 404, not
403 — this codebase's established non-enumeration discipline (006/007/008) treats
capability-denial the same as membership-denial for canvas/card/edge endpoints.
"""
from tests.brainstorm.conftest import setup_project
from tests.tenancy_conftest_shared import new_client_for, seed_project_membership, user_id_of


class TestTenantIsolation:
    def test_non_member_get_canvas_returns_404(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "a")

        outsider = new_client_for(client, sent_emails, "brainstorm-outsider-a@example.com")
        resp = outsider.get(f"/projects/{project['id']}/brainstorm/canvas")
        assert resp.status_code == 404, resp.text

    def test_non_member_create_card_returns_404(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "b")

        outsider = new_client_for(client, sent_emails, "brainstorm-outsider-b@example.com")
        resp = outsider.post(
            f"/projects/{project['id']}/brainstorm/cards",
            json={"position_x": 0, "position_y": 0, "idea": {"mode": "new", "title": "Nope"}},
        )
        assert resp.status_code == 404, resp.text

    def test_viewer_role_cannot_create_card_gets_404(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "c")

        viewer = new_client_for(client, sent_emails, "brainstorm-viewer-c@example.com")
        seed_project_membership(user_id_of(viewer), project["id"], "VIEWER")

        resp = viewer.post(
            f"/projects/{project['id']}/brainstorm/cards",
            json={"position_x": 0, "position_y": 0, "idea": {"mode": "new", "title": "Nope"}},
        )
        assert resp.status_code == 404, resp.text

        # But the same VIEWER can read the canvas (brainstorm:view).
        read_resp = viewer.get(f"/projects/{project['id']}/brainstorm/canvas")
        assert read_resp.status_code == 200, read_resp.text
