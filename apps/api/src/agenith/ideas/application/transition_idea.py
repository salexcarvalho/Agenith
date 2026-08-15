"""Transition Idea lifecycle application service (feature 006, US2, T027).

Capability (`idea:transition`) is checked by the router before this is called.
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.ideas.domain.entities import Idea, IdeaState
from agenith.ideas.domain.errors import ConcurrentTransitionConflict, IdeaNotFound
from agenith.ideas.domain.lifecycle_state_machine import validate_transition
from agenith.ideas.infrastructure.repository import IdeaRepository


def transition_idea(
    db: DbSession,
    actor_user_id: uuid.UUID,
    idea_id: uuid.UUID,
    to_state: IdeaState,
    rationale: str | None = None,
) -> Idea:
    """Move an Idea to `to_state`, recording actor/timestamp/rationale (FR-007).

    Raises:
        IdeaNotFound: If the Idea does not exist.
        InvalidTransition: If `to_state` is not reachable from the Idea's current state (FR-004).
        TerminalStateImmutable: If the Idea is already in a terminal state (FR-005).
        ConcurrentTransitionConflict: If a concurrent transition changed the state first (FR-012).
    """
    repo = IdeaRepository(db)
    idea = repo.get_idea_by_id(idea_id)
    if idea is None:
        raise IdeaNotFound(f"Idea {idea_id} not found")

    # Validates against the state machine before attempting the DB write — raises
    # TerminalStateImmutable/InvalidTransition on any invalid edge (FR-004, FR-005).
    validate_transition(idea.state, to_state)

    updated = repo.transition_with_optimistic_lock(
        idea_id=idea_id,
        expected_from_state=idea.state,
        to_state=to_state,
        actor_user_id=actor_user_id,
        rationale=rationale,
    )
    if updated is None:
        raise ConcurrentTransitionConflict(
            f"Idea {idea_id} state changed concurrently since it was last read"
        )
    return updated
