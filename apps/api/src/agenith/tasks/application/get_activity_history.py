"""Merge Task creation, moves, checklist changes, comments, and dependencies into one
chronological timeline (feature 007, US4, T050, FR-013). Mirrors 006's
`get_activity_history.py` pattern. Not a table — a derived view (data-model.md).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.orm import Session as DbSession

from agenith.tasks.domain.errors import TaskNotFound
from agenith.tasks.infrastructure.repository import TaskRepository


@dataclass(frozen=True)
class ActivityEvent:
    type: str  # "created" | "moved" | "checklist" | "comment" | "dependency"
    actor_user_id: uuid.UUID
    timestamp: datetime
    data: dict


def get_activity_history(db: DbSession, task_id: uuid.UUID) -> list[ActivityEvent]:
    """Return the merged chronological activity timeline for a Task.

    Raises:
        TaskNotFound: If the Task does not exist.
    """
    repo = TaskRepository(db)
    task = repo.get_task_by_id(task_id)
    if task is None:
        raise TaskNotFound(f"Task {task_id} not found")

    events: list[ActivityEvent] = [
        ActivityEvent(
            type="created",
            actor_user_id=task.reporter_id,
            timestamp=task.created_at,
            data={"task_id": str(task.id), "title": task.title},
        )
    ]

    for move in repo.list_move_log_for_task(task_id):
        events.append(
            ActivityEvent(
                type="moved",
                actor_user_id=move.actor_user_id,
                timestamp=move.created_at,
                data={
                    "from_column_id": str(move.from_column_id),
                    "to_column_id": str(move.to_column_id),
                },
            )
        )

    for item in repo.list_checklist_items_for_task(task_id):
        events.append(
            ActivityEvent(
                type="checklist",
                actor_user_id=task.reporter_id,
                timestamp=item.created_at,
                data={
                    "item_id": str(item.id),
                    "text": item.text,
                    "completed": item.completed,
                },
            )
        )

    for comment in repo.list_comments_for_task(task_id):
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

    for dependency in repo.list_dependencies_for_task(task_id):
        events.append(
            ActivityEvent(
                type="dependency",
                actor_user_id=dependency.created_by,
                timestamp=dependency.created_at,
                data={
                    "blocking_task_id": str(dependency.blocking_task_id),
                    "blocked_task_id": str(dependency.blocked_task_id),
                },
            )
        )

    events.sort(key=lambda e: e.timestamp)
    return events
