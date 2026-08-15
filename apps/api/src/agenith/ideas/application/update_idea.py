"""Update Idea application service (feature 006, US1, T018).

Capability (`idea:edit`) is checked by the router before this is called.
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.ideas.application.create_idea import MAX_TITLE_LENGTH
from agenith.ideas.domain.entities import TERMINAL_STATES, Idea
from agenith.ideas.domain.errors import IdeaNotFound, IdeaTitleInvalid
from agenith.ideas.infrastructure.repository import IdeaRepository


class IdeaStateImmutable(Exception):
    """Idea is in a terminal state; title/description/tags edits are rejected (FR-003)."""


def update_idea(
    db: DbSession,
    idea_id: uuid.UUID,
    title: str | None = None,
    description: str | None = None,
    tags: list[str] | None = None,
    tags_provided: bool = False,
) -> Idea:
    """Edit title/description/tags on a non-terminal-state Idea.

    Raises:
        IdeaNotFound: If the Idea does not exist.
        IdeaStateImmutable: If the Idea is in a terminal state (FR-003).
        IdeaTitleInvalid: If a new title is empty or exceeds MAX_TITLE_LENGTH.
    """
    repo = IdeaRepository(db)
    idea = repo.get_idea_by_id(idea_id)
    if idea is None:
        raise IdeaNotFound(f"Idea {idea_id} not found")

    if idea.state in TERMINAL_STATES:
        raise IdeaStateImmutable(f"Idea {idea_id} is in terminal state {idea.state}")

    if title is not None and (len(title.strip()) == 0 or len(title) > MAX_TITLE_LENGTH):
        raise IdeaTitleInvalid(f"Idea title must be 1-{MAX_TITLE_LENGTH} characters")

    updated = repo.update_idea_fields(
        idea_id=idea_id,
        title=title,
        description=description,
        tags=tags,
        tags_provided=tags_provided,
    )
    assert updated is not None
    return updated
