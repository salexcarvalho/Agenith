"""Feature 030 US2 — edit, approve (013-gated), discard (T018)."""
from tests.ideas.conftest import setup_project
from tests.ideas.test_specification_draft import (
    _approved_idea,
    _configure_eligible_model,
    _mock_spec_output,
)
from tests.tenancy_conftest_shared import new_client_for, seed_project_membership, user_id_of


def _draft(client, sent_emails, monkeypatch, suffix, auto_policy=True):
    org, _ws, project = setup_project(client, sent_emails, suffix)
    _configure_eligible_model(client, org["id"])
    if auto_policy:
        client.put(
            f"/project/{project['id']}/approvals/policy/INTERNAL_WRITE",
            json={"autonomy_level": "AUTO"},
        )
    idea = _approved_idea(client, project["id"])
    _mock_spec_output(monkeypatch)
    spec = client.post(f"/projects/{project['id']}/ideas/{idea['id']}/specifications").json()
    return project, idea, spec


class TestEditAndApprove:
    def test_section_edit_round_trips_and_keeps_version(self, client, sent_emails, monkeypatch):
        project, idea, spec = _draft(client, sent_emails, monkeypatch, "sp-edit")

        response = client.patch(
            f"/projects/{project['id']}/ideas/{idea['id']}/specifications/{spec['id']}/sections/risks",
            json={"content": "## Riscos\n- migração de dados"},
        )
        assert response.status_code == 200, response.text
        updated = response.json()
        assert updated["sections"]["risks"] == "## Riscos\n- migração de dados"
        assert updated["version"] == spec["version"]

        reload = client.get(
            f"/projects/{project['id']}/ideas/{idea['id']}/specifications"
        ).json()[0]
        assert reload["sections"]["risks"] == "## Riscos\n- migração de dados"

    def test_unknown_section_rejected(self, client, sent_emails, monkeypatch):
        project, idea, spec = _draft(client, sent_emails, monkeypatch, "sp-badsec")
        response = client.patch(
            f"/projects/{project['id']}/ideas/{idea['id']}/specifications/{spec['id']}/sections/budget",
            json={"content": "x"},
        )
        assert response.status_code == 422

    def test_approve_makes_current_and_transitions_idea_to_planned(
        self, client, sent_emails, monkeypatch
    ):
        project, idea, spec = _draft(client, sent_emails, monkeypatch, "sp-approve")

        response = client.post(
            f"/projects/{project['id']}/ideas/{idea['id']}/specifications/{spec['id']}/approve"
        )
        assert response.status_code == 200, response.text
        approved = response.json()
        me = client.get("/users/me").json()
        assert approved["status"] == "current" and approved["approved_by"] == me["id"]

        idea_now = client.get(f"/ideas/{idea['id']}").json()
        assert idea_now["state"] == "PLANNED"
        activity = client.get(f"/ideas/{idea['id']}/activity").json()["events"]
        assert any(e["type"] == "transition" for e in activity)

        current = client.get(
            f"/projects/{project['id']}/ideas/{idea['id']}/specifications/current"
        ).json()
        assert current["id"] == spec["id"]

    def test_approved_specification_is_immutable(self, client, sent_emails, monkeypatch):
        project, idea, spec = _draft(client, sent_emails, monkeypatch, "sp-immutable")
        client.post(f"/projects/{project['id']}/ideas/{idea['id']}/specifications/{spec['id']}/approve")

        response = client.patch(
            f"/projects/{project['id']}/ideas/{idea['id']}/specifications/{spec['id']}/sections/scope",
            json={"content": "hack"},
        )
        assert response.status_code == 409
        assert response.json()["detail"]["error"]["code"] == "specification_immutable"

    def test_default_policy_blocks_then_approval_unblocks(self, client, sent_emails, monkeypatch):
        project, idea, spec = _draft(client, sent_emails, monkeypatch, "sp-policy", auto_policy=False)

        blocked = client.post(
            f"/projects/{project['id']}/ideas/{idea['id']}/specifications/{spec['id']}/approve"
        )
        assert blocked.status_code == 202, blocked.text
        request_id = blocked.json()["approval_request_id"]

        # nothing changed while blocked
        assert client.get(f"/ideas/{idea['id']}").json()["state"] == "APPROVED"
        still = client.get(
            f"/projects/{project['id']}/ideas/{idea['id']}/specifications"
        ).json()[0]
        assert still["status"] == "draft"

        approver = new_client_for(client, sent_emails, "sp-approver@example.com")
        seed_project_membership(user_id_of(approver), project["id"], role="MEMBER", approver=True)
        decision = approver.post(
            f"/projects/{project['id']}/approvals/requests/{request_id}/decisions",
            json={"decision": "approve", "rationale": "Spec revisada seção a seção."},
        )
        assert decision.status_code == 201

        unblocked = client.post(
            f"/projects/{project['id']}/ideas/{idea['id']}/specifications/{spec['id']}/approve"
        )
        assert unblocked.status_code == 200
        assert client.get(f"/ideas/{idea['id']}").json()["state"] == "PLANNED"

    def test_discard_is_terminal_and_draft_only(self, client, sent_emails, monkeypatch):
        project, idea, spec = _draft(client, sent_emails, monkeypatch, "sp-discard")

        response = client.post(
            f"/projects/{project['id']}/ideas/{idea['id']}/specifications/{spec['id']}/discard"
        )
        assert response.status_code == 200
        assert response.json()["status"] == "discarded"
        # discarded cannot be approved
        after = client.post(
            f"/projects/{project['id']}/ideas/{idea['id']}/specifications/{spec['id']}/approve"
        )
        assert after.status_code == 409
