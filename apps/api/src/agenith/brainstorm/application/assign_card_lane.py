"""Assign a BrainstormCard to a lane (or unassign it) (feature 028)."""

from __future__ import annotations

import uuid

from sqlalchemy import update as sql_update

from agenith.brainstorm.infrastructure.models import BrainstormCardModel
from agenith.brainstorm.infrastructure.repository import BrainstormRepository


def assign_card_lane(
    db,
    *,
    card_id: uuid.UUID,
    lane_id: uuid.UUID | None,
) -> None:
    """Set or clear a card's lane assignment.

    - If `lane_id` is a UUID, the card is assigned to that lane.
    - If `lane_id` is `None`, the card is unassigned (moved to the
      default "unassigned" group).

    This is the card-equivalent of `move_card`: both mutate where a card
    sits on the board. It reuses `BRAINSTORM_CARD_EDIT` capability.
    """
    repo = BrainstormRepository(db)

    # Verify the card exists and belongs to the canvas
    card = repo.get_card_by_id(card_id)
    if card is None:
        raise ValueError(f"Card {card_id} not found")

    # If lane_id is provided, verify the lane exists and belongs to the same canvas
    if lane_id is not None:
        lane = repo.get_lane_by_id(lane_id)
        if lane is None:
            raise ValueError(f"Lane {lane_id} not found")
        if lane.canvas_id != card.canvas_id:
            raise ValueError(f"Lane {lane_id} does not belong to the card's canvas")

    # Update the card's lane_id
    stmt = sql_update(BrainstormCardModel).where(BrainstormCardModel.id == card_id).values(lane_id=lane_id)
    result = repo.db.execute(stmt)
    if result.rowcount == 0:  # type: ignore[attr-defined]
        raise ValueError(f"Card {card_id} not found")
    repo.db.flush()