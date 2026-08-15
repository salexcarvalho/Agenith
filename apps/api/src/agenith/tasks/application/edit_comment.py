"""Edit Task comment application service (feature 007, US4, T048 — mirrors 006's edit_comment.py)."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.tasks.domain.entities import TaskComment
from agenith.tasks.domain.errors import CommentNotFound, NotCommentAuthor
from agenith.tasks.infrastructure.repository import TaskRepository


def edit_comment(
    db: DbSession, actor_user_id: uuid.UUID, comment_id: uuid.UUID, body: str
) -> TaskComment:
    """Raises:
    CommentNotFound: If the comment does not exist.
    NotCommentAuthor: If `actor_user_id` did not author the comment.
    """
    repo = TaskRepository(db)
    comment = repo.get_comment_by_id(comment_id)
    if comment is None:
        raise CommentNotFound(f"Comment {comment_id} not found")
    if comment.author_user_id != actor_user_id:
        raise NotCommentAuthor(f"User {actor_user_id} is not the author of comment {comment_id}")

    updated = repo.edit_comment(comment_id=comment_id, body=body)
    assert updated is not None
    return updated
