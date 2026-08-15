"""Move a card to a new position (feature 009, US1/US4, T020/T030).

Capability (`brainstorm:card:edit`) is checked by the router before this is called.
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.brainstorm.domain.entities import BrainstormCard
from agenith.brainstorm.domain.errors import CardNotFound
from agenith.brainstorm.infrastructure.repository import BrainstormRepository


def move_card(db: DbSession, card_id: uuid.UUID, position_x: float, position_y: float) -> BrainstormCard:
    """Move a card to a new position (FR-004, FR-009 per-card last-write-wins).

    Raises:
        CardNotFound: If the card does not exist.
    """
    updated = BrainstormRepository(db).move_card(card_id, position_x, position_y)
    if updated is None:
        raise CardNotFound(f"Card {card_id} not found")
    return updated
