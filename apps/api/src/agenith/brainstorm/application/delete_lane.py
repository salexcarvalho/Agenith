"""Delete a BrainstormLane, blocked while non-empty (feature 028).

 Mirrors `delete_column` from feature 007: raises `LaneHasCards`
 if the lane still contains one or more cards.
"""

from __future__ import annotations

import uuid

from agenith.brainstorm.domain.errors import LaneHasCards
from agenith.brainstorm.infrastructure.repository import BrainstormRepository


def delete_lane(db, *, lane_id: uuid.UUID) -> None:
    """Delete a lane, blocked if it still contains cards.

    Raises `LaneHasCards` with the card count if the lane is non-empty.
    """
    repo = BrainstormRepository(db)
    card_count = repo.count_cards_in_lane(lane_id)

    if card_count > 0:
        raise LaneHasCards(card_count)

    repo.delete_lane(lane_id)