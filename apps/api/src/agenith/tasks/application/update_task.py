"""Update Task application service (feature 007, US2, T032).

Capability (`task:edit`) is checked by the router before this is called.
"""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy.orm import Session as DbSession

from agenith.tasks.domain.entities import Task
from agenith.tasks.domain.errors import TaskNotFound, TaskTitleInvalid
from agenith.tasks.infrastructure.repository import TaskRepository

MAX_TITLE_LENGTH = 200


def update_task(
    db: DbSession,
    task_id: uuid.UUID,
    title: str | None = None,
    description: str | None = None,
    description_provided: bool = False,
    priority: str | None = None,
    priority_provided: bool = False,
    due_date: date | None = None,
    due_date_provided: bool = False,
    labels: list[str] | None = None,
    labels_provided: bool = False,
    assignee_ids: list[uuid.UUID] | None = None,
    assignee_ids_provided: bool = False,
) -> Task:
    """Update a Task's core attributes (FR-006).

    Raises:
        TaskNotFound: If the Task does not exist.
        TaskTitleInvalid: If a new title is empty or exceeds MAX_TITLE_LENGTH.
    """
    if title is not None and (len(title.strip()) == 0 or len(title) > MAX_TITLE_LENGTH):
        raise TaskTitleInvalid(f"Task title must be 1-{MAX_TITLE_LENGTH} characters")

    updated = TaskRepository(db).update_task_fields(
        task_id=task_id,
        title=title,
        description=description,
        description_provided=description_provided,
        priority=priority,
        priority_provided=priority_provided,
        due_date=due_date,
        due_date_provided=due_date_provided,
        labels=labels,
        labels_provided=labels_provided,
        assignee_ids=assignee_ids,
        assignee_ids_provided=assignee_ids_provided,
    )
    if updated is None:
        raise TaskNotFound(f"Task {task_id} not found")
    return updated
