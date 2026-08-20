"""Feature 030 US1 — RBAC boundaries for specification routes (T011)."""
from tests.ideas.conftest import setup_project
from tests.ideas.test_specification_draft import (
    _approved_idea,
    _configure_eligible_model,
    _mock_spec_output,
)
from tests.tenancy_conftest_shared import new_client_for, seed_project_membership, user_id_of


class TestSpecificationAuthz:
    def test_viewer_reads_but_cannot_draft(self, client, sent_emails, monkeypatch):
        org, _ws, project = setup_project(client, sent_emails, "spec-authz")
        _configure_eligible_model(client, org["id"])
        idea = _approved_idea(client, project["id"])
        _mock_spec_output(monkeypatch)
        client.post(f"/projects/{project['id']}/ideas/{idea['id']}/specifications")

        viewer = new_client_for(client, sent_emails, "spec-viewer@example.com")
        seed_project_membership(user_id_of(viewer), project["id"], "VIEWER")

        listing = viewer.get(f"/projects/{project['id']}/ideas/{idea['id']}/specifications")
        assert listing.status_code == 200 and len(listing.json()) == 1
        assert viewer.post(
            f"/projects/{project['id']}/ideas/{idea['id']}/specifications"
        ).status_code == 404

    def test_non_member_sees_nothing(self, client, sent_emails, monkeypatch):
        org, _ws, project = setup_project(client, sent_emails, "spec-stranger")
        _configure_eligible_model(client, org["id"])
        idea = _approved_idea(client, project["id"])
        _mock_spec_output(monkeypatch)
        client.post(f"/projects/{project['id']}/ideas/{idea['id']}/specifications")

        outsider = new_client_for(client, sent_emails, "spec-outsider@example.com")
        assert outsider.get(
            f"/projects/{project['id']}/ideas/{idea['id']}/specifications"
        ).status_code == 404
        assert outsider.post(
            f"/projects/{project['id']}/ideas/{idea['id']}/specifications"
        ).status_code == 404
