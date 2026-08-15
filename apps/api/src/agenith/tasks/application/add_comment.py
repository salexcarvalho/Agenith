"""Add Task comment application service (feature 007, US4, T048 — mirrors 006's add_comment.py).

Capability (`task:comment`) is checked by the router before this is called.
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.tasks.domain.entities import TaskComment
from agenith.tasks.infrastructure.repository import TaskRepository


def add_comment(db: DbSession, actor_user_id: uuid.UUID, task_id: uuid.UUID, body: str) -> TaskComment:
    return TaskRepository(db).add_comment(
        id=uuid.uuid4(), task_id=task_id, author_user_id=actor_user_id, body=body
    )
