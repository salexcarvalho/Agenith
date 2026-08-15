"""Create an edge between two cards on the same canvas (feature 009, US2, T035).

Capability (`brainstorm:edge:manage`) is checked by the router before this is called.
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.brainstorm.domain.entities import BrainstormEdge
from agenith.brainstorm.domain.errors import CardNotFound, CrossProjectEdge, SelfEdge
from agenith.brainstorm.infrastructure.repository import BrainstormRepository


def create_edge(
    db: DbSession,
    actor_user_id: uuid.UUID,
    canvas_id: uuid.UUID,
    from_card_id: uuid.UUID,
    to_card_id: uuid.UUID,
) -> BrainstormEdge:
    """Create an edge connecting two cards belonging to this canvas.

    Raises:
        SelfEdge: If from_card_id == to_card_id.
        CardNotFound: If either card does not exist.
        CrossProjectEdge: If either card does not belong to `canvas_id` (FR-007).
    """
    if from_card_id == to_card_id:
        raise SelfEdge("An edge cannot connect a card to itself")

    repo = BrainstormRepository(db)
    from_card = repo.get_card_by_id(from_card_id)
    to_card = repo.get_card_by_id(to_card_id)
    if from_card is None or to_card is None:
        raise CardNotFound("One or both cards do not exist")
    if from_card.canvas_id != canvas_id or to_card.canvas_id != canvas_id:
        raise CrossProjectEdge("Both cards must belong to the same Project's canvas")

    return repo.create_edge(
        id=uuid.uuid4(),
        canvas_id=canvas_id,
        from_card_id=from_card_id,
        to_card_id=to_card_id,
        created_by=actor_user_id,
    )
