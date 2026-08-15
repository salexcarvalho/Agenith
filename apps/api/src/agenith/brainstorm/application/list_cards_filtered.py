"""List a canvas's cards annotated with their Idea's title/state, optionally filtered.

(feature 009, US1/US3, T043, FR-010). Cards are never deleted/altered by filtering — this
is a read-only projection combining `brainstorm`'s cards with 006's `Idea` data.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session as DbSession

from agenith.brainstorm.domain.entities import BrainstormCard
from agenith.brainstorm.infrastructure.repository import BrainstormRepository
from agenith.ideas.domain.entities import IdeaState
from agenith.ideas.infrastructure.repository import IdeaRepository


@dataclass(frozen=True)
class CardWithIdea:
    card: BrainstormCard
    idea_title: str
    idea_state: IdeaState


def list_cards_filtered(
    db: DbSession, canvas_id: uuid.UUID, idea_state_filter: IdeaState | None = None
) -> list[CardWithIdea]:
    brainstorm_repo = BrainstormRepository(db)
    idea_repo = IdeaRepository(db)

    cards = brainstorm_repo.list_cards(canvas_id)
    result: list[CardWithIdea] = []
    for card in cards:
        idea = idea_repo.get_idea_by_id(card.idea_id)
        if idea is None:
            continue
        if idea_state_filter is not None and idea.state != idea_state_filter:
            continue
        result.append(CardWithIdea(card=card, idea_title=idea.title, idea_state=idea.state))
    return result
