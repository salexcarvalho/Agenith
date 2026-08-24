"""Unit tests for the Idea lifecycle state machine (feature 006, T010)."""

import pytest

from agenith.ideas.domain.entities import IdeaState
from agenith.ideas.domain.errors import InvalidTransition, TerminalStateImmutable
from agenith.ideas.domain.lifecycle_state_machine import validate_transition

VALID_EDGES: set[tuple[IdeaState, IdeaState]] = {
    (IdeaState.DRAFT, IdeaState.PROPOSED),
    (IdeaState.DRAFT, IdeaState.ARCHIVED),
    (IdeaState.PROPOSED, IdeaState.IN_REVIEW),
    (IdeaState.PROPOSED, IdeaState.ARCHIVED),
    (IdeaState.IN_REVIEW, IdeaState.APPROVED),
    (IdeaState.IN_REVIEW, IdeaState.REJECTED),
    (IdeaState.IN_REVIEW, IdeaState.ARCHIVED),
    (IdeaState.APPROVED, IdeaState.PLANNED),
    (IdeaState.APPROVED, IdeaState.REJECTED),
    (IdeaState.APPROVED, IdeaState.ARCHIVED),
    (IdeaState.PLANNED, IdeaState.IN_EXECUTION),
    (IdeaState.PLANNED, IdeaState.ARCHIVED),
    (IdeaState.IN_EXECUTION, IdeaState.DONE),
    (IdeaState.IN_EXECUTION, IdeaState.ARCHIVED),
}

TERMINAL_STATES: set[IdeaState] = {IdeaState.DONE, IdeaState.REJECTED, IdeaState.ARCHIVED}

ALL_STATES = list(IdeaState)


# Named helpers instead of inline lambdas: `pytest.mark.parametrize` accepts `Iterable[object]`,
# and that expected type propagates back into `sorted`, so an inline `key=lambda p: ...` gets
# its parameter solved as `object` and fails type checking.
def _edge_key(edge: tuple[IdeaState, IdeaState]) -> tuple[str, str]:
    return (edge[0].value, edge[1].value)


def _state_key(state: IdeaState) -> str:
    return state.value


SORTED_EDGES: list[tuple[IdeaState, IdeaState]] = sorted(VALID_EDGES, key=_edge_key)
SORTED_TERMINAL_STATES: list[IdeaState] = sorted(TERMINAL_STATES, key=_state_key)


class TestValidEdges:
    @pytest.mark.parametrize("from_state,to_state", SORTED_EDGES)
    def test_valid_edge_succeeds(self, from_state, to_state):
        validate_transition(from_state, to_state)  # must not raise


class TestInvalidEdges:
    """Every (from, to) pair in the full 9x9 cross product NOT in VALID_EDGES is rejected."""

    @pytest.mark.parametrize(
        "from_state,to_state",
        [
            (f, t)
            for f in ALL_STATES
            for t in ALL_STATES
            if (f, t) not in VALID_EDGES and f != t
        ],
    )
    def test_invalid_pair_rejected(self, from_state, to_state):
        if from_state in TERMINAL_STATES:
            with pytest.raises(TerminalStateImmutable):
                validate_transition(from_state, to_state)
        else:
            with pytest.raises(InvalidTransition):
                validate_transition(from_state, to_state)

    def test_draft_to_approved_directly_rejected(self):
        with pytest.raises(InvalidTransition):
            validate_transition(IdeaState.DRAFT, IdeaState.APPROVED)

    @pytest.mark.parametrize("terminal_state", SORTED_TERMINAL_STATES)
    def test_no_outgoing_transition_from_terminal_state(self, terminal_state):
        for target in ALL_STATES:
            if target == terminal_state:
                continue
            with pytest.raises(TerminalStateImmutable):
                validate_transition(terminal_state, target)

    def test_rejected_unreachable_from_draft_proposed_planned_in_execution(self):
        for source in (
            IdeaState.DRAFT,
            IdeaState.PROPOSED,
            IdeaState.PLANNED,
            IdeaState.IN_EXECUTION,
        ):
            with pytest.raises(InvalidTransition):
                validate_transition(source, IdeaState.REJECTED)
