"""Add comment to an Idea (feature 006, US3, T036).

Capability (`idea:comment`) is checked by the router before this is called. Allowed
regardless of Idea state, including terminal states (Edge Cases, FR-009).
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.ideas.domain.entities import IdeaComment
from agenith.ideas.domain.errors import IdeaNotFound
from agenith.ideas.infrastructure.repository import IdeaRepository


def add_comment(
    db: DbSession, actor_user_id: uuid.UUID, idea_id: uuid.UUID, body: str
) -> IdeaComment:
    """Add a comment to an Idea.

    Raises:
        IdeaNotFound: If the Idea does not exist.
    """
    repo = IdeaRepository(db)
    if repo.get_idea_by_id(idea_id) is None:
        raise IdeaNotFound(f"Idea {idea_id} not found")

    return repo.add_comment(
        id=uuid.uuid4(), idea_id=idea_id, author_user_id=actor_user_id, body=body
    )
