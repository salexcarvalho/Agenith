"""Feature 029 US2 — the apply is policy-gated and capability-gated (T023)."""
from tests.brainstorm.conftest import setup_project
from tests.brainstorm.test_trigger_analysis import (
    _add_cards,
    _configure_eligible_model,
    _default_classifier,
    _enable_analyst,
    _mock_openai_classification,
)
from tests.tenancy_conftest_shared import new_client_for, seed_project_membership, user_id_of


def _proposed_analysis(client, sent_emails, monkeypatch, suffix):
    org, _ws, project = setup_project(client, sent_emails, suffix)
    _configure_eligible_model(client, org["id"])
    _enable_analyst(client, project["id"])
    _add_cards(client, project["id"], ["One", "Two"])
    _mock_openai_classification(monkeypatch, _default_classifier)
    analysis = client.post(f"/projects/{project['id']}/brainstorm/analyses").json()
    return project, analysis


class TestApplyPolicy:
    def test_default_policy_blocks_apply_writing_nothing_then_approval_unblocks(
        self, client, sent_emails, monkeypatch
    ):
        # 013's fail-closed default: INTERNAL_WRITE -> HUMAN_REQUIRED. No policy configured here.
        project, analysis = _proposed_analysis(client, sent_emails, monkeypatch, "pol-block")

        blocked = client.post(
            f"/projects/{project['id']}/brainstorm/analyses/{analysis['id']}/apply"
        )
        assert blocked.status_code == 202, blocked.text
        request_id = blocked.json()["approval_request_id"]

        # FR-010: nothing was written while blocked
        canvas = client.get(f"/projects/{project['id']}/brainstorm/canvas").json()
        assert canvas["lanes"] == [] and all(c["lane_id"] is None for c in canvas["cards"])
        still = client.get(
            f"/projects/{project['id']}/brainstorm/analyses/{analysis['id']}"
        ).json()
        assert still["status"] == "proposed"

        # a qualified approver approves; the same apply now proceeds
        approver = new_client_for(client, sent_emails, "an-pol-approver@example.com")
        seed_project_membership(user_id_of(approver), project["id"], role="MEMBER", approver=True)
        decision = approver.post(
            f"/projects/{project['id']}/approvals/requests/{request_id}/decisions",
            json={"decision": "approve", "rationale": "Reviewed the proposal card by card."},
        )
        assert decision.status_code == 201, decision.text

        applied = client.post(
            f"/projects/{project['id']}/brainstorm/analyses/{analysis['id']}/apply"
        )
        assert applied.status_code == 200, applied.text
        assert applied.json()["analysis"]["status"] == "applied"
        canvas = client.get(f"/projects/{project['id']}/brainstorm/canvas").json()
        assert all(c["lane_id"] is not None for c in canvas["cards"])

    def test_rejected_approval_keeps_apply_blocked(self, client, sent_emails, monkeypatch):
        project, analysis = _proposed_analysis(client, sent_emails, monkeypatch, "pol-rej")

        blocked = client.post(
            f"/projects/{project['id']}/brainstorm/analyses/{analysis['id']}/apply"
        )
        request_id = blocked.json()["approval_request_id"]

        approver = new_client_for(client, sent_emails, "an-pol-rejector@example.com")
        seed_project_membership(user_id_of(approver), project["id"], role="MEMBER", approver=True)
        approver.post(
            f"/projects/{project['id']}/approvals/requests/{request_id}/decisions",
            json={"decision": "reject", "rationale": "Not now."},
        )

        # a second apply attempt opens a fresh request (the rejected one does not authorize)
        again = client.post(
            f"/projects/{project['id']}/brainstorm/analyses/{analysis['id']}/apply"
        )
        assert again.status_code == 202
        assert again.json()["approval_request_id"] != request_id
        canvas = client.get(f"/projects/{project['id']}/brainstorm/canvas").json()
        assert canvas["lanes"] == []

    def test_viewer_cannot_apply_or_dismiss(self, client, sent_emails, monkeypatch):
        project, analysis = _proposed_analysis(client, sent_emails, monkeypatch, "pol-viewer")

        viewer = new_client_for(client, sent_emails, "an-pol-viewer@example.com")
        seed_project_membership(user_id_of(viewer), project["id"], "VIEWER")

        assert viewer.post(
            f"/projects/{project['id']}/brainstorm/analyses/{analysis['id']}/apply"
        ).status_code == 404
        assert viewer.post(
            f"/projects/{project['id']}/brainstorm/analyses/{analysis['id']}/dismiss"
        ).status_code == 404
