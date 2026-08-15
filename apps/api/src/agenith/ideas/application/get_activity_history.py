"""Merge Idea creation, transitions, and comments into one chronological timeline.

(feature 006, US3, T037, FR-010). Not a table — a derived view (data-model.md).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session as DbSession

from agenith.ideas.domain.errors import IdeaNotFound
from agenith.ideas.infrastructure.repository import IdeaRepository


@dataclass(frozen=True)
class ActivityEvent:
    type: str  # "created" | "transition" | "comment"
    actor_user_id: uuid.UUID
    timestamp: datetime
    data: dict


def get_activity_history(db: DbSession, idea_id: uuid.UUID) -> list[ActivityEvent]:
    """Return the merged chronological activity timeline for an Idea.

    Raises:
        IdeaNotFound: If the Idea does not exist.
    """
    repo = IdeaRepository(db)
    idea = repo.get_idea_by_id(idea_id)
    if idea is None:
        raise IdeaNotFound(f"Idea {idea_id} not found")

    events: list[ActivityEvent] = [
        ActivityEvent(
            type="created",
            actor_user_id=idea.created_by,
            timestamp=idea.created_at,
            data={"idea_id": str(idea.id), "title": idea.title},
        )
    ]

    for transition in repo.list_transitions_for_idea(idea_id):
        events.append(
            ActivityEvent(
                type="transition",
                actor_user_id=transition.actor_user_id,
                timestamp=transition.created_at,
                data={
                    "from_state": transition.from_state.value,
                    "to_state": transition.to_state.value,
                    "rationale": transition.rationale,
                },
            )
        )

    for comment in repo.list_comments_for_idea(idea_id):
        events.append(
            ActivityEvent(
                type="comment",
                actor_user_id=comment.author_user_id,
                timestamp=comment.created_at,
                data={
                    "comment_id": str(comment.id),
                    "body": comment.body,
                    "edited_at": comment.edited_at.isoformat() if comment.edited_at else None,
                    "deleted_at": comment.deleted_at.isoformat() if comment.deleted_at else None,
                },
            )
        )

    events.sort(key=lambda e: e.timestamp)
    return events
