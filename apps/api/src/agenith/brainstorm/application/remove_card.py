"""Remove a card from the canvas (feature 009, US1, T021).

Capability (`brainstorm:card:delete`) is checked by the router before this is called.
Never touches the underlying Idea (FR-005) — only the card row and its edges (DB
ON DELETE CASCADE on brainstorm_edges.from_card_id/to_card_id).
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.brainstorm.domain.errors import CardNotFound
from agenith.brainstorm.infrastructure.repository import BrainstormRepository


def remove_card(db: DbSession, card_id: uuid.UUID) -> None:
    """Raises CardNotFound if the card does not exist."""
    if not BrainstormRepository(db).remove_card(card_id):
        raise CardNotFound(f"Card {card_id} not found")
