"""Manage Task checklist application service (feature 007, US4, T047).

Capability (`task:edit`) is checked by the router before this is called.
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.tasks.domain.entities import TaskChecklistItem
from agenith.tasks.domain.errors import ChecklistItemNotFound
from agenith.tasks.domain.ordering import rank_between
from agenith.tasks.infrastructure.repository import TaskRepository


def add_checklist_item(db: DbSession, task_id: uuid.UUID, text: str) -> TaskChecklistItem:
    repo = TaskRepository(db)
    last_position = repo.get_last_checklist_position(task_id)
    position = rank_between(last_position, None)
    return repo.add_checklist_item(id=uuid.uuid4(), task_id=task_id, text=text, position=position)


def update_checklist_item(
    db: DbSession,
    item_id: uuid.UUID,
    text: str | None = None,
    completed: bool | None = None,
    position: str | None = None,
) -> TaskChecklistItem:
    """Raises:
    ChecklistItemNotFound: If the checklist item does not exist.
    """
    updated = TaskRepository(db).update_checklist_item(
        item_id=item_id, text=text, completed=completed, position=position
    )
    if updated is None:
        raise ChecklistItemNotFound(f"Checklist item {item_id} not found")
    return updated
