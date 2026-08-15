"""Create Idea application service (feature 006, US1, T017).

Capability (`idea:create`) is checked by the router before this is called — this
service performs domain validation and persistence only.
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.ideas.domain.entities import Idea
from agenith.ideas.domain.errors import IdeaTitleInvalid
from agenith.ideas.infrastructure.repository import IdeaRepository

MAX_TITLE_LENGTH = 200


def create_idea(
    db: DbSession,
    actor_user_id: uuid.UUID,
    project_id: uuid.UUID,
    title: str,
    description: str | None = None,
    tags: list[str] | None = None,
) -> Idea:
    """Create an Idea in DRAFT state.

    Raises:
        IdeaTitleInvalid: If title is empty or exceeds MAX_TITLE_LENGTH.
    """
    if not title or len(title.strip()) == 0 or len(title) > MAX_TITLE_LENGTH:
        raise IdeaTitleInvalid(f"Idea title must be 1-{MAX_TITLE_LENGTH} characters")

    return IdeaRepository(db).create_idea(
        id=uuid.uuid4(),
        project_id=project_id,
        title=title,
        description=description,
        tags=tags,
        created_by=actor_user_id,
    )
