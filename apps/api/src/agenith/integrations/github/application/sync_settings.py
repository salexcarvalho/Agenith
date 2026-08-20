"""Feature 033 US3 — per-project auto-move on issue close (ADR-0014 §3).

Default OFF. When ON, the move triggered by an inbound `issues.closed` is an INTERNAL_WRITE
under 013: AUTO moves and records; HUMAN_REQUIRED creates an approval request and nothing
moves until it is approved (poll-on-read re-drive from the mirror read).
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from agenith.approvals.application.check_policy import check_policy
from agenith.approvals.domain.entities import PolicyCheckOutcome, RequestStatus, RiskClass
from agenith.boards.infrastructure.repository import BoardRepository
from agenith.integrations.github.infrastructure.models import ProjectSyncSettingsModel
from agenith.projects.infrastructure.repository import ProjectRepository
from agenith.tasks.application.move_task import move_task
from agenith.tasks.domain.errors import StalePosition, WipLimitExceeded
from agenith.tasks.infrastructure.models import TaskModel
from agenith.workspaces.infrastructure.repository import WorkspaceRepository


class InvalidTargetColumn(Exception):
    """Target column must belong to one of the project's boards."""


@dataclass(frozen=True)
class SyncSettings:
    auto_move_on_issue_close: bool
    target_column_id: uuid.UUID | None


def get_sync_settings(db: DbSession, project_id: uuid.UUID) -> SyncSettings:
    model = db.execute(
        select(ProjectSyncSettingsModel).where(ProjectSyncSettingsModel.project_id == project_id)
    ).scalar_one_or_none()
    if model is None:
        return SyncSettings(auto_move_on_issue_close=False, target_column_id=None)
    return SyncSettings(
        auto_move_on_issue_close=model.auto_move_on_issue_close,
        target_column_id=model.target_column_id,
    )


def _column_in_project(db: DbSession, project_id: uuid.UUID, column_id: uuid.UUID) -> bool:
    board_repo = BoardRepository(db)
    for board in board_repo.list_boards_for_project(project_id):
        if any(c.id == column_id for c in board_repo.list_columns_for_board(board.id)):
            return True
    return False


def update_sync_settings(
    db: DbSession,
    actor_user_id: uuid.UUID,
    project_id: uuid.UUID,
    auto_move_on_issue_close: bool,
    target_column_id: uuid.UUID | None,
) -> SyncSettings:
    if auto_move_on_issue_close and (
        target_column_id is None or not _column_in_project(db, project_id, target_column_id)
    ):
        raise InvalidTargetColumn()
    model = db.execute(
        select(ProjectSyncSettingsModel).where(ProjectSyncSettingsModel.project_id == project_id)
    ).scalar_one_or_none()
    if model is None:
        model = ProjectSyncSettingsModel(
            project_id=project_id,
            auto_move_on_issue_close=auto_move_on_issue_close,
            target_column_id=target_column_id,
            updated_by=actor_user_id,
        )
        db.add(model)
    else:
        model.auto_move_on_issue_close = auto_move_on_issue_close
        model.target_column_id = target_column_id
        model.updated_by = actor_user_id
    db.flush()
    return SyncSettings(
        auto_move_on_issue_close=model.auto_move_on_issue_close,
        target_column_id=model.target_column_id,
    )


def _last_position_in_column(db: DbSession, column_id: uuid.UUID) -> str:
    rows = db.execute(select(TaskModel.position).where(TaskModel.column_id == column_id)).all()
    positions = sorted(row[0] for row in rows)
    return (positions[-1] + "n") if positions else "n"


def _execute_auto_move(db: DbSession, actor_user_id: uuid.UUID, task_id: uuid.UUID, target_column_id: uuid.UUID) -> bool:
    task = db.get(TaskModel, task_id)
    if task is None or task.column_id == target_column_id:
        return False
    if not _column_in_project(db, task.project_id, target_column_id):
        return False  # column removed after configuration ⇒ treated as OFF (spec edge case)
    try:
        move_task(db, actor_user_id, task_id, target_column_id, _last_position_in_column(db, target_column_id))
    except (WipLimitExceeded, StalePosition):
        return False  # mirror stays; divergence shows instead of forcing a move
    return True


def maybe_auto_move(db: DbSession, project_id: uuid.UUID, task_id: uuid.UUID) -> None:
    """Called after a `closed` mirror write. Policy check happens ONLY when the opt-in is on."""
    settings = _load_enabled_settings(db, project_id)
    if settings is None:
        return
    project = ProjectRepository(db).get_by_id(project_id)
    if project is None:
        return
    workspace = WorkspaceRepository(db).get_by_id(project.workspace_id)
    if workspace is None or settings.target_column_id is None:
        return
    outcome, _request_id = check_policy(
        db,
        RiskClass.INTERNAL_WRITE,
        project_id,
        settings.updated_by,  # the human who enabled the automation owns the write
        action_context={
            "kind": "github_auto_move",
            "task_id": str(task_id),
            "target_column_id": str(settings.target_column_id),
        },
        workspace_id=workspace.id,
        organization_id=workspace.organization_id,
    )
    if outcome in (PolicyCheckOutcome.PROCEED, PolicyCheckOutcome.PROCEED_WITH_LOG):
        _execute_auto_move(db, settings.updated_by, task_id, settings.target_column_id)
    # blocked: the approval request exists; finalize_auto_move_if_approved re-drives later.


def _load_enabled_settings(db: DbSession, project_id: uuid.UUID) -> ProjectSyncSettingsModel | None:
    model = db.execute(
        select(ProjectSyncSettingsModel).where(ProjectSyncSettingsModel.project_id == project_id)
    ).scalar_one_or_none()
    if model is None or not model.auto_move_on_issue_close or model.target_column_id is None:
        return None
    return model


def finalize_auto_move_if_approved(db: DbSession, project_id: uuid.UUID, task_id: uuid.UUID) -> None:
    """013's poll-on-read re-drive: an approved github_auto_move request for this task is
    honored when the mirror is next read. Idempotent — a task already in the target column
    is skipped."""
    from agenith.approvals.infrastructure.repository import ApprovalRepository

    settings = _load_enabled_settings(db, project_id)
    if settings is None:
        return
    for request in ApprovalRepository(db).list_requests_for_project(project_id):
        if (
            request.status == RequestStatus.APPROVED
            and request.action_context.get("kind") == "github_auto_move"
            and request.action_context.get("task_id") == str(task_id)
        ):
            _execute_auto_move(
                db,
                request.initiating_actor_id,
                task_id,
                uuid.UUID(request.action_context["target_column_id"]),
            )
            return
