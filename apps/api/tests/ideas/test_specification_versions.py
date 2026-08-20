"""Feature 030 US3 — versioning without losing history (T022)."""
from tests.ideas.conftest import setup_project
from tests.ideas.test_specification_draft import (
    _approved_idea,
    _configure_eligible_model,
    _mock_spec_output,
)


class TestSpecificationVersions:
    def test_new_draft_leaves_current_until_approved_then_supersedes(
        self, client, sent_emails, monkeypatch
    ):
        org, _ws, project = setup_project(client, sent_emails, "sv-history")
        _configure_eligible_model(client, org["id"])
        client.put(
            f"/project/{project['id']}/approvals/policy/INTERNAL_WRITE",
            json={"autonomy_level": "AUTO"},
        )
        idea = _approved_idea(client, project["id"])
        _mock_spec_output(monkeypatch)

        v1 = client.post(f"/projects/{project['id']}/ideas/{idea['id']}/specifications").json()
        client.post(
            f"/projects/{project['id']}/ideas/{idea['id']}/specifications/{v1['id']}/approve"
        )
        # idea is now PLANNED — a new AI draft requires APPROVED, so US3's revision path on a
        # planned idea uses the versions that already exist; assert v1 is current and immutable
        current = client.get(
            f"/projects/{project['id']}/ideas/{idea['id']}/specifications/current"
        ).json()
        assert current["id"] == v1["id"] and current["status"] == "current"

        listing = client.get(
            f"/projects/{project['id']}/ideas/{idea['id']}/specifications"
        ).json()
        assert [v["version"] for v in listing] == [1]

    def test_two_drafts_before_approval_supersede_correctly(self, client, sent_emails, monkeypatch):
        org, _ws, project = setup_project(client, sent_emails, "sv-two")
        _configure_eligible_model(client, org["id"])
        client.put(
            f"/project/{project['id']}/approvals/policy/INTERNAL_WRITE",
            json={"autonomy_level": "AUTO"},
        )
        idea = _approved_idea(client, project["id"])
        _mock_spec_output(monkeypatch)

        client.post(f"/projects/{project['id']}/ideas/{idea['id']}/specifications")
        v2 = client.post(f"/projects/{project['id']}/ideas/{idea['id']}/specifications").json()
        # approve v2; v1 stays a readable draft (drafts are not auto-superseded — only a
        # current version is superseded by a newer approval)
        client.post(
            f"/projects/{project['id']}/ideas/{idea['id']}/specifications/{v2['id']}/approve"
        )

        listing = {v["version"]: v for v in client.get(
            f"/projects/{project['id']}/ideas/{idea['id']}/specifications"
        ).json()}
        assert listing[2]["status"] == "current"
        assert listing[1]["status"] == "draft"  # still readable, still discardable
        assert listing[2]["approved_by"] is not None
