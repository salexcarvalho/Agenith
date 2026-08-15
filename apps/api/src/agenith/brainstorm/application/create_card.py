"""Create a Brainstorm card, new or existing Idea (feature 009, US1, T019).

Capability (`brainstorm:card:create`) is checked by the router before this is called.
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.brainstorm.domain.entities import BrainstormCard
from agenith.brainstorm.domain.errors import CanvasNotFound, CrossProjectIdeaLink
from agenith.brainstorm.infrastructure.repository import BrainstormRepository
from agenith.ideas.application.create_idea import create_idea as create_idea_service
from agenith.ideas.domain.errors import IdeaTitleInvalid
from agenith.ideas.infrastructure.repository import IdeaRepository


def create_card_new_idea(
    db: DbSession,
    actor_user_id: uuid.UUID,
    canvas_id: uuid.UUID,
    position_x: float,
    position_y: float,
    title: str,
    description: str | None = None,
    tags: list[str] | None = None,
) -> BrainstormCard:
    """Create a card that also creates a brand-new Idea (FR-002 mode "new").

    Raises:
        CanvasNotFound: If the canvas does not exist.
        IdeaTitleInvalid: If title is empty or exceeds the max length (propagated from 006).
    """
    repo = BrainstormRepository(db)
    canvas = repo.get_canvas_by_id(canvas_id)
    if canvas is None:
        raise CanvasNotFound(f"Canvas {canvas_id} not found")

    idea = create_idea_service(
        db=db,
        actor_user_id=actor_user_id,
        project_id=canvas.project_id,
        title=title,
        description=description,
        tags=tags,
    )
    return repo.create_card(
        id=uuid.uuid4(),
        canvas_id=canvas_id,
        idea_id=idea.id,
        position_x=position_x,
        position_y=position_y,
        created_by=actor_user_id,
    )


def create_card_existing_idea(
    db: DbSession,
    actor_user_id: uuid.UUID,
    canvas_id: uuid.UUID,
    position_x: float,
    position_y: float,
    idea_id: uuid.UUID,
) -> BrainstormCard:
    """Create a card referencing an existing Idea (FR-002 mode "existing").

    Raises:
        CanvasNotFound: If the canvas does not exist.
        CrossProjectIdeaLink: If the Idea belongs to a different Project (FR-003).
    """
    repo = BrainstormRepository(db)
    canvas = repo.get_canvas_by_id(canvas_id)
    if canvas is None:
        raise CanvasNotFound(f"Canvas {canvas_id} not found")

    idea = IdeaRepository(db).get_idea_by_id(idea_id)
    if idea is None or idea.project_id != canvas.project_id:
        raise CrossProjectIdeaLink(f"Idea {idea_id} does not belong to Project {canvas.project_id}")

    return repo.create_card(
        id=uuid.uuid4(),
        canvas_id=canvas_id,
        idea_id=idea_id,
        position_x=position_x,
        position_y=position_y,
        created_by=actor_user_id,
    )


__all__ = ["IdeaTitleInvalid", "create_card_existing_idea", "create_card_new_idea"]
