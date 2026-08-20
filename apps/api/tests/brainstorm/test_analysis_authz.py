"""Feature 029 US1 — RBAC boundaries for analysis routes (T013)."""
from tests.brainstorm.conftest import setup_project
from tests.brainstorm.test_trigger_analysis import (
    _add_cards,
    _configure_eligible_model,
    _default_classifier,
    _enable_analyst,
    _mock_openai_classification,
)
from tests.tenancy_conftest_shared import new_client_for, seed_project_membership, user_id_of


class TestAnalysisAuthz:
    def test_viewer_reads_but_cannot_trigger_or_rename(self, client, sent_emails, monkeypatch):
        org, _ws, project = setup_project(client, sent_emails, "an-authz")
        _configure_eligible_model(client, org["id"])
        _enable_analyst(client, project["id"])
        _add_cards(client, project["id"], ["One"])
        _mock_openai_classification(monkeypatch, _default_classifier)
        analysis = client.post(f"/projects/{project['id']}/brainstorm/analyses").json()

        viewer = new_client_for(client, sent_emails, "an-viewer@example.com")
        seed_project_membership(user_id_of(viewer), project["id"], "VIEWER")

        assert viewer.get(f"/projects/{project['id']}/brainstorm/analyses/current").status_code == 200
        assert viewer.post(f"/projects/{project['id']}/brainstorm/analyses").status_code == 404
        group_id = analysis["groups"][0]["id"]
        assert viewer.patch(
            f"/projects/{project['id']}/brainstorm/analyses/{analysis['id']}/groups/{group_id}",
            json={"name": "x"},
        ).status_code == 404

    def test_non_member_sees_nothing(self, client, sent_emails, monkeypatch):
        org, _ws, project = setup_project(client, sent_emails, "an-stranger")
        _configure_eligible_model(client, org["id"])
        _enable_analyst(client, project["id"])
        _add_cards(client, project["id"], ["One"])
        _mock_openai_classification(monkeypatch, _default_classifier)
        client.post(f"/projects/{project['id']}/brainstorm/analyses")

        outsider = new_client_for(client, sent_emails, "an-stranger2@example.com")
        assert outsider.get(f"/projects/{project['id']}/brainstorm/analyses/current").status_code == 404
        assert outsider.post(f"/projects/{project['id']}/brainstorm/analyses").status_code == 404
