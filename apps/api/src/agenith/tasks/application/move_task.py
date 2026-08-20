"""Move Task application service (feature 007, US3, T039).

Capability (`task:move`) is checked by the router before this is called.
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.tasks.domain.entities import Task
from agenith.tasks.domain.errors import TaskNotFound
from agenith.tasks.infrastructure.repository import TaskRepository


def move_task(
    db: DbSession,
    actor_user_id: uuid.UUID,
    task_id: uuid.UUID,
    new_column_id: uuid.UUID,
    new_position: str,
) -> Task:
    """Move a Task to `new_column_id`/`new_position`, atomically WIP-checked (FR-007/FR-008).

    Raises:
        TaskNotFound: If the Task does not exist.
        WipLimitExceeded: If `new_column_id` is at its WIP limit (FR-008).
        StalePosition: If a concurrent move already changed the Task (FR-009).
    """
    repo = TaskRepository(db)
    task = repo.get_task_by_id(task_id)
    if task is None:
        raise TaskNotFound(f"Task {task_id} not found")

    moved = repo.move_task(
        task_id=task_id,
        actor_user_id=actor_user_id,
        expected_column_id=task.column_id,
        expected_position=task.position,
        new_column_id=new_column_id,
        new_position=new_position,
    )

    # Feature 033 (ADR-0014 §2): a human move is the resolution path for GitHub-mirror
    # divergence — recompute it so reaching the final column clears the flag.
    from agenith.integrations.github.application.process_webhook import recompute_divergence

    recompute_divergence(db, task_id)
    return moved
