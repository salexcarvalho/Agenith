"""Integration test for concurrent lifecycle-transition conflict (feature 006, US2: T025, FR-012).

Exercises `transition_with_optimistic_lock` directly with two independent DB sessions to
simulate a genuine race: both read the Idea while it is still DRAFT; one commits a
transition to PROPOSED; the other's conditional UPDATE (still targeting `state = 'DRAFT'`)
must affect zero rows and be detected as a conflict — the exact FR-012 mechanism, not
just a state-machine re-check against already-fresh state.
"""
import uuid

from tests.ideas.conftest import setup_project


def _create_idea(client, project_id, title="Race idea"):
    return client.post(f"/projects/{project_id}/ideas", json={"title": title}).json()


class TestConcurrentTransitions:
    def test_exactly_one_of_two_concurrent_transitions_succeeds(self, client, sent_emails):
        from agenith.ideas.domain.entities import IdeaState
        from agenith.ideas.infrastructure.repository import IdeaRepository
        from agenith.identity.api import dependencies as deps_module

        _org, _ws, project = setup_project(client, sent_emails, "n")
        idea = _create_idea(client, project["id"])
        idea_id = uuid.UUID(idea["id"])
        actor_id = uuid.UUID(idea["created_by"])

        db_a = deps_module._session_factory()
        db_b = deps_module._session_factory()
        try:
            repo_a = IdeaRepository(db_a)
            repo_b = IdeaRepository(db_b)

            # Both "read" the Idea while it is DRAFT (simulating two clients racing).
            assert repo_a.get_idea_by_id(idea_id).state == IdeaState.DRAFT
            assert repo_b.get_idea_by_id(idea_id).state == IdeaState.DRAFT

            winner = repo_a.transition_with_optimistic_lock(
                idea_id=idea_id,
                expected_from_state=IdeaState.DRAFT,
                to_state=IdeaState.PROPOSED,
                actor_user_id=actor_id,
                rationale=None,
            )
            db_a.commit()
            assert winner is not None
            assert winner.state == IdeaState.PROPOSED

            loser = repo_b.transition_with_optimistic_lock(
                idea_id=idea_id,
                expected_from_state=IdeaState.DRAFT,
                to_state=IdeaState.ARCHIVED,
                actor_user_id=actor_id,
                rationale=None,
            )
            db_b.rollback()
            assert loser is None

            final = repo_a.get_idea_by_id(idea_id)
            assert final.state == IdeaState.PROPOSED
        finally:
            db_a.close()
            db_b.close()
