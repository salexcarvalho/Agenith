"""Boards API routes (feature 007).

All endpoints require a valid session plus a capability check against 004's extended
capability matrix. Unauthorized requests get 404 (non-enumeration, FR-019), including
when the caller has Project membership but lacks the specific capability, per
contracts/boards-tasks-api.md's discipline (mirrors 006's precedent).
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from agenith.boards.application.create_board import create_board as create_board_service
from agenith.boards.application.manage_columns import ColumnUpdate
from agenith.boards.application.manage_columns import delete_column as delete_column_service
from agenith.boards.application.manage_columns import update_columns as update_columns_service
from agenith.boards.domain.entities import Board, Column
from agenith.boards.domain.errors import BoardNameInvalid, ColumnHasTasks, ColumnNotFound
from agenith.boards.infrastructure.repository import BoardRepository
from agenith.identity.api.dependencies import get_current_session, get_db
from agenith.identity.domain.entities import Session as SessionEntity
from agenith.memberships.domain.capability_matrix import Capability, has_capability
from agenith.memberships.infrastructure.repository import MembershipRepository

router = APIRouter(tags=["boards"])


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": {"code": "not_found"}})


def _require_project_capability(
    membership_repo: MembershipRepository, user_id: UUID, project_id: UUID, capability: Capability
) -> None:
    membership = membership_repo.get_project_membership(user_id, project_id)
    if membership is None:
        raise _not_found()
    if not has_capability("project", membership.role, capability):
        raise _not_found()


def _get_board_or_404(repo: BoardRepository, board_id: UUID) -> Board:
    board = repo.get_board_by_id(board_id)
    if board is None:
        raise _not_found()
    return board


class ColumnResponse(BaseModel):
    id: UUID
    name: str
    position: str
    wip_limit: int | None = None

    @staticmethod
    def from_entity(column: Column) -> ColumnResponse:
        return ColumnResponse(
            id=column.id, name=column.name, position=column.position, wip_limit=column.wip_limit
        )


class CreateBoardRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)


class BoardResponse(BaseModel):
    id: UUID
    name: str
    columns: list[ColumnResponse]


class BoardListItem(BaseModel):
    id: UUID
    name: str
    created_at: datetime


class BoardListResponse(BaseModel):
    boards: list[BoardListItem]


@router.post("/projects/{project_id}/boards", status_code=status.HTTP_201_CREATED)
def create_board_route(
    project_id: UUID,
    body: CreateBoardRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> BoardResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.BOARD_CREATE)

    try:
        board, columns = create_board_service(
            db=db, actor_user_id=session.user_id, project_id=project_id, name=body.name
        )
    except BoardNameInvalid as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)) from None

    return BoardResponse(
        id=board.id, name=board.name, columns=[ColumnResponse.from_entity(c) for c in columns]
    )


@router.get("/projects/{project_id}/boards")
def list_project_boards_route(
    project_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> BoardListResponse:
    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, project_id) is None:
        raise _not_found()

    boards = BoardRepository(db).list_boards_for_project(project_id)
    return BoardListResponse(
        boards=[BoardListItem(id=b.id, name=b.name, created_at=b.created_at) for b in boards]
    )


@router.get("/boards/{board_id}")
def get_board_route(
    board_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> BoardResponse:
    board_repo = BoardRepository(db)
    board = _get_board_or_404(board_repo, board_id)

    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, board.project_id) is None:
        raise _not_found()

    columns = board_repo.list_columns_for_board(board_id)
    return BoardResponse(id=board.id, name=board.name, columns=[ColumnResponse.from_entity(c) for c in columns])


class ColumnUpdateRequest(BaseModel):
    id: UUID | None = None
    name: str = Field(..., min_length=1, max_length=200)
    position: str | None = None
    wip_limit: int | None = None


class UpdateColumnsRequest(BaseModel):
    columns: list[ColumnUpdateRequest]


class ColumnListResponse(BaseModel):
    columns: list[ColumnResponse]


@router.patch("/boards/{board_id}/columns")
def update_columns_route(
    board_id: UUID,
    body: UpdateColumnsRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> ColumnListResponse:
    board_repo = BoardRepository(db)
    board = _get_board_or_404(board_repo, board_id)

    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, board.project_id, Capability.BOARD_EDIT)

    updates = [
        ColumnUpdate(
            id=item.id,
            name=item.name,
            position=item.position,
            wip_limit=item.wip_limit,
            wip_limit_provided="wip_limit" in item.model_fields_set,
        )
        for item in body.columns
    ]

    try:
        columns = update_columns_service(db=db, board_id=board_id, updates=updates)
    except ColumnNotFound:
        raise _not_found() from None

    return ColumnListResponse(columns=[ColumnResponse.from_entity(c) for c in columns])


class DeleteColumnResponse(BaseModel):
    status: str = "deleted"


@router.delete("/boards/{board_id}/columns/{column_id}")
def delete_column_route(
    board_id: UUID,
    column_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> DeleteColumnResponse:
    board_repo = BoardRepository(db)
    board = _get_board_or_404(board_repo, board_id)

    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, board.project_id, Capability.BOARD_EDIT)

    column = board_repo.get_column_by_id(column_id)
    if column is None or column.board_id != board_id:
        raise _not_found()

    try:
        delete_column_service(db=db, column_id=column_id)
    except ColumnNotFound:
        raise _not_found() from None
    except ColumnHasTasks as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": {"code": "column_has_tasks", "task_count": e.task_count}},
        ) from None

    return DeleteColumnResponse()
