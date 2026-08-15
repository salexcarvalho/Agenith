"""Manage Board columns application service (feature 007, US1, T024).

Capability (`board:edit`) is checked by the router before this is called.
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.boards.domain.entities import Column
from agenith.boards.domain.errors import ColumnHasTasks, ColumnNotFound
from agenith.boards.infrastructure.repository import BoardRepository
from agenith.tasks.domain.ordering import rank_between


class ColumnUpdate:
    def __init__(
        self,
        id: uuid.UUID | None,
        name: str,
        position: str | None,
        wip_limit: int | None,
        wip_limit_provided: bool,
    ):
        self.id = id
        self.name = name
        self.position = position
        self.wip_limit = wip_limit
        self.wip_limit_provided = wip_limit_provided


def update_columns(db: DbSession, board_id: uuid.UUID, updates: list[ColumnUpdate]) -> list[Column]:
    """Bulk rename/reorder/WIP-limit update, and create new columns for items with no `id` (FR-003)."""
    repo = BoardRepository(db)
    last_position = next(
        (c.position for c in reversed(repo.list_columns_for_board(board_id))), None
    )
    for update in updates:
        if update.id is not None:
            existing = repo.get_column_by_id(update.id)
            if existing is None or existing.board_id != board_id:
                raise ColumnNotFound(f"Column {update.id} not found on Board {board_id}")
            repo.update_column_fields(
                column_id=update.id,
                name=update.name,
                position=update.position,
                wip_limit=update.wip_limit,
                wip_limit_provided=update.wip_limit_provided,
            )
            if update.position is not None:
                last_position = update.position
        else:
            position = update.position or rank_between(last_position, None)
            repo.create_column(
                board_id=board_id, name=update.name, position=position, wip_limit=update.wip_limit
            )
            last_position = position

    return repo.list_columns_for_board(board_id)


def delete_column(db: DbSession, column_id: uuid.UUID) -> None:
    """Delete a Column, blocked while it still contains one or more Tasks (FR-004)."""
    repo = BoardRepository(db)
    column = repo.get_column_by_id(column_id)
    if column is None:
        raise ColumnNotFound(f"Column {column_id} not found")

    task_count = repo.count_tasks_in_column(column_id)
    if task_count > 0:
        raise ColumnHasTasks(task_count)

    repo.delete_column(column_id)
