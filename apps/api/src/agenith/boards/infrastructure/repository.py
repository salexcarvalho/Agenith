"""Board/Column repository (CRUD, default-template creation, delete-block)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession

from agenith.boards.domain.entities import DEFAULT_COLUMN_TEMPLATE, Board, Column
from agenith.boards.infrastructure.models import BoardModel, ColumnModel
from agenith.tasks.domain.ordering import rank_between
from agenith.tasks.infrastructure.models import TaskModel


class BoardRepository:
    """Repository for Board and Column persistence."""

    def __init__(self, db: DbSession):
        self.db = db

    # Board

    def create_board_with_default_columns(
        self, id: uuid.UUID, project_id: uuid.UUID, name: str, created_by: uuid.UUID
    ) -> tuple[Board, list[Column]]:
        now = datetime.now(UTC)
        board_model = BoardModel(
            id=id, project_id=project_id, name=name, created_by=created_by, created_at=now, updated_at=now
        )
        self.db.add(board_model)
        self.db.flush()

        columns: list[Column] = []
        prev_position: str | None = None
        for column_name in DEFAULT_COLUMN_TEMPLATE:
            position = rank_between(prev_position, None)
            prev_position = position
            column_model = ColumnModel(
                id=uuid.uuid4(), board_id=id, name=column_name, position=position, wip_limit=None
            )
            self.db.add(column_model)
            columns.append(self._column_model_to_entity(column_model))
        self.db.flush()

        return self._board_model_to_entity(board_model), columns

    def get_board_by_id(self, board_id: uuid.UUID) -> Board | None:
        model = self.db.query(BoardModel).filter_by(id=board_id).first()
        return self._board_model_to_entity(model) if model is not None else None

    def list_boards_for_project(self, project_id: uuid.UUID) -> list[Board]:
        models = (
            self.db.query(BoardModel)
            .filter(BoardModel.project_id == project_id)
            .order_by(BoardModel.created_at.asc())
            .all()
        )
        return [self._board_model_to_entity(model) for model in models]

    # Column

    def get_column_by_id(self, column_id: uuid.UUID) -> Column | None:
        model = self.db.query(ColumnModel).filter_by(id=column_id).first()
        return self._column_model_to_entity(model) if model is not None else None

    def list_columns_for_board(self, board_id: uuid.UUID) -> list[Column]:
        models = (
            self.db.query(ColumnModel)
            .filter(ColumnModel.board_id == board_id)
            .order_by(ColumnModel.position.asc())
            .all()
        )
        return [self._column_model_to_entity(model) for model in models]

    def update_column_fields(
        self,
        column_id: uuid.UUID,
        name: str | None = None,
        position: str | None = None,
        wip_limit: int | None = None,
        wip_limit_provided: bool = False,
    ) -> Column | None:
        model = self.db.query(ColumnModel).filter_by(id=column_id).first()
        if model is None:
            return None
        if name is not None:
            model.name = name
        if position is not None:
            model.position = position
        if wip_limit_provided:
            model.wip_limit = wip_limit
        self.db.flush()
        return self._column_model_to_entity(model)

    def create_column(
        self, board_id: uuid.UUID, name: str, position: str, wip_limit: int | None
    ) -> Column:
        model = ColumnModel(
            id=uuid.uuid4(), board_id=board_id, name=name, position=position, wip_limit=wip_limit
        )
        self.db.add(model)
        self.db.flush()
        return self._column_model_to_entity(model)

    def count_tasks_in_column(self, column_id: uuid.UUID) -> int:
        return self.db.execute(
            select(func.count()).select_from(TaskModel).where(TaskModel.column_id == column_id)
        ).scalar_one()

    def delete_column(self, column_id: uuid.UUID) -> None:
        model = self.db.query(ColumnModel).filter_by(id=column_id).first()
        if model is not None:
            self.db.delete(model)
            self.db.flush()

    # Entity converters

    @staticmethod
    def _board_model_to_entity(model: BoardModel) -> Board:
        return Board(
            id=model.id,
            project_id=model.project_id,
            name=model.name,
            created_by=model.created_by,
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    @staticmethod
    def _column_model_to_entity(model: ColumnModel) -> Column:
        return Column(
            id=model.id,
            board_id=model.board_id,
            name=model.name,
            position=model.position,
            wip_limit=model.wip_limit,
        )
