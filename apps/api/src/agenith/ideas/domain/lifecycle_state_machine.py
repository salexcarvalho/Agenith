"""Idea lifecycle state machine (feature 006).

Pure state-machine validation for Idea transitions. Framework-free: no SQLAlchemy
imports. Mirrors 004's `invitation_state_machine.py` pattern (research.md Decision 1).
"""
from agenith.ideas.domain.entities import TERMINAL_STATES, IdeaState
from agenith.ideas.domain.errors import InvalidTransition, TerminalStateImmutable

# Exhaustive transition graph (spec.md FR-004, FR-005, FR-006).
_GRAPH: dict[IdeaState, frozenset[IdeaState]] = {
    IdeaState.DRAFT: frozenset({IdeaState.PROPOSED, IdeaState.ARCHIVED}),
    IdeaState.PROPOSED: frozenset({IdeaState.IN_REVIEW, IdeaState.ARCHIVED}),
    IdeaState.IN_REVIEW: frozenset(
        {IdeaState.APPROVED, IdeaState.REJECTED, IdeaState.ARCHIVED}
    ),
    IdeaState.APPROVED: frozenset(
        {IdeaState.PLANNED, IdeaState.REJECTED, IdeaState.ARCHIVED}
    ),
    IdeaState.PLANNED: frozenset({IdeaState.IN_EXECUTION, IdeaState.ARCHIVED}),
    IdeaState.IN_EXECUTION: frozenset({IdeaState.DONE, IdeaState.ARCHIVED}),
    IdeaState.DONE: frozenset(),
    IdeaState.REJECTED: frozenset(),
    IdeaState.ARCHIVED: frozenset(),
}


def validate_transition(from_state: IdeaState, to_state: IdeaState) -> None:
    """Validate an Idea lifecycle transition.

    Args:
        from_state: The Idea's current state.
        to_state: The requested target state.

    Raises:
        TerminalStateImmutable: If `from_state` is DONE/REJECTED/ARCHIVED (FR-005).
        InvalidTransition: If `to_state` is not a valid edge from `from_state` (FR-004).
    """
    if from_state in TERMINAL_STATES:
        raise TerminalStateImmutable(
            f"Idea is in terminal state {from_state}; no further transitions allowed"
        )

    if to_state not in _GRAPH[from_state]:
        raise InvalidTransition(
            f"Cannot transition from {from_state} to {to_state}; "
            f"valid targets are {sorted(s.value for s in _GRAPH[from_state])}"
        )
