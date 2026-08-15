"""Delete (soft) an Idea comment (feature 006, US3, T036) — author-only (FR-011)."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.ideas.domain.entities import IdeaComment
from agenith.ideas.domain.errors import CommentNotFound, NotCommentAuthor
from agenith.ideas.infrastructure.repository import IdeaRepository


def delete_comment(
    db: DbSession, actor_user_id: uuid.UUID, comment_id: uuid.UUID
) -> IdeaComment:
    """Soft-delete a comment, setting `deleted_at` (FR-011) — never a hard delete.

    Raises:
        CommentNotFound: If the comment does not exist.
        NotCommentAuthor: If the caller is not the comment's author.
    """
    repo = IdeaRepository(db)
    comment = repo.get_comment_by_id(comment_id)
    if comment is None:
        raise CommentNotFound(f"Comment {comment_id} not found")
    if comment.author_user_id != actor_user_id:
        raise NotCommentAuthor("Only the comment's author may delete it")

    updated = repo.delete_comment(comment_id=comment_id)
    assert updated is not None
    return updated
