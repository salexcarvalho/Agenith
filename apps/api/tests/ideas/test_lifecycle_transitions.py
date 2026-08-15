"""Integration tests for Idea lifecycle transitions (feature 006, US2: T020-T024, T026)."""
import pytest
from sqlalchemy.exc import IntegrityError

from tests.ideas.conftest import setup_project


def _create_idea(client, project_id, title="Idea"):
    return client.post(f"/projects/{project_id}/ideas", json={"title": title}).json()


class TestLifecycleTransitions:
    def test_full_sequence_records_actor_and_timestamp(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "h")
        idea = _create_idea(client, project["id"])

        for to_state in ("PROPOSED", "IN_REVIEW", "APPROVED"):
            resp = client.post(
                f"/ideas/{idea['id']}/transition",
                json={"to_state": to_state, "rationale": "looks good"} if to_state == "APPROVED" else {"to_state": to_state},
            )
            assert resp.status_code == 200, resp.text
            assert resp.json()["state"] == to_state

        activity = client.get(f"/ideas/{idea['id']}/activity").json()["events"]
        transitions = [e for e in activity if e["type"] == "transition"]
        assert len(transitions) == 3
        for t in transitions:
            assert t["actor_user_id"] is not None
            assert t["timestamp"] is not None

    def test_reject_from_in_review_is_terminal(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "i")
        idea = _create_idea(client, project["id"])
        client.post(f"/ideas/{idea['id']}/transition", json={"to_state": "PROPOSED"})
        client.post(f"/ideas/{idea['id']}/transition", json={"to_state": "IN_REVIEW"})

        resp = client.post(f"/ideas/{idea['id']}/transition", json={"to_state": "REJECTED"})
        assert resp.status_code == 200, resp.text
        assert resp.json()["state"] == "REJECTED"

        again = client.post(f"/ideas/{idea['id']}/transition", json={"to_state": "APPROVED"})
        assert again.status_code == 409, again.text
        assert again.json()["detail"]["error"]["code"] == "invalid_transition"

    def test_archive_from_any_non_terminal_state_succeeds(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "j")
        idea = _create_idea(client, project["id"])
        client.post(f"/ideas/{idea['id']}/transition", json={"to_state": "PROPOSED"})

        resp = client.post(f"/ideas/{idea['id']}/transition", json={"to_state": "ARCHIVED"})
        assert resp.status_code == 200, resp.text
        assert resp.json()["state"] == "ARCHIVED"

    def test_draft_to_approved_directly_rejected(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "k")
        idea = _create_idea(client, project["id"])

        resp = client.post(f"/ideas/{idea['id']}/transition", json={"to_state": "APPROVED"})
        assert resp.status_code == 409, resp.text
        assert resp.json()["detail"]["error"]["code"] == "invalid_transition"

    @pytest.mark.parametrize("terminal_via", ["REJECTED", "ARCHIVED"])
    def test_terminal_state_rejects_further_transitions(self, client, sent_emails, terminal_via):
        _org, _ws, project = setup_project(client, sent_emails, f"l-{terminal_via}")
        idea = _create_idea(client, project["id"])
        if terminal_via == "REJECTED":
            client.post(f"/ideas/{idea['id']}/transition", json={"to_state": "PROPOSED"})
            client.post(f"/ideas/{idea['id']}/transition", json={"to_state": "IN_REVIEW"})
            client.post(f"/ideas/{idea['id']}/transition", json={"to_state": "REJECTED"})
        else:
            client.post(f"/ideas/{idea['id']}/transition", json={"to_state": "ARCHIVED"})

        resp = client.post(f"/ideas/{idea['id']}/transition", json={"to_state": "PROPOSED"})
        assert resp.status_code == 409, resp.text
        assert resp.json()["detail"]["error"]["code"] == "invalid_transition"

    def test_actor_user_id_is_not_null_at_db_constraint_level(self, client, sent_emails):
        """T026: bypass the application layer entirely — repository-level NOT NULL enforcement."""
        import uuid

        from agenith.ideas.domain.entities import IdeaState
        from agenith.ideas.infrastructure.repository import IdeaRepository
        from agenith.identity.api import dependencies as deps_module

        _org, _ws, project = setup_project(client, sent_emails, "m")
        idea = _create_idea(client, project["id"])

        db = deps_module._session_factory()
        try:
            repo = IdeaRepository(db)
            with pytest.raises(IntegrityError):
                repo.create_transition_direct(
                    idea_id=uuid.UUID(idea["id"]),
                    from_state=IdeaState.DRAFT,
                    to_state=IdeaState.PROPOSED,
                    actor_user_id=None,
                )
        finally:
            db.rollback()
            db.close()
