"""Apply a task plan as real Tasks (feature 031, US2 — the human materialization).

Ordering (FR-006/FR-007/FR-008, ADR 0013, research D3): one 013 INTERNAL_WRITE check
before any write (poll-on-read re-drive, sixth consumer of the pattern); the target
board/column is validated up front; then, atomically, every kept entry becomes a Task
via 007's create_task with the applying user as reporter, plus one task_spec_refs row
linking it to the generating specification version. Any failure rolls the whole apply
back — a plan is one batch decision, unlike 029's per-card resolutions.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from sqlalchemy.orm import Session as DbSession

from agenith.approvals.application.check_policy import check_policy
from agenith.approvals.domain.entities import PolicyCheckOutcome, RequestStatus, RiskClass
from agenith.approvals.infrastructure.repository import ApprovalRepository
from agenith.boards.infrastructure.repository import BoardRepository
from agenith.config import Settings
from agenith.projects.infrastructure.repository import ProjectRepository
from agenith.tasks.application.create_task import create_task
from agenith.tasks.domain.entities import TaskPlan, TaskPlanStatus
from agenith.tasks.domain.errors import InvalidPlanTarget, PlanNotFound, PlanNotProposed
from agenith.tasks.infrastructure.repository import TaskPlanRepository
from agenith.workspaces.infrastructure.repository import WorkspaceRepository


@dataclass(frozen=True)
class ApplyPlanResult:
    plan: TaskPlan | None
    created_task_ids: list[uuid.UUID] = field(default_factory=list)
    blocked_approval_request_id: uuid.UUID | None = None


def apply_task_plan(
    db: DbSession,
    actor_user_id: uuid.UUID,
    project_id: uuid.UUID,
    plan_id: uuid.UUID,
    board_id: uuid.UUID,
    column_id: uuid.UUID,
    settings: Settings,
) -> ApplyPlanResult:
    repo = TaskPlanRepository(db)
    plan = repo.get_plan(plan_id)
    if plan is None or plan.project_id != project_id:
        raise PlanNotFound()
    if plan.status != TaskPlanStatus.PROPOSED:
        raise PlanNotProposed()

    # FR-008: validate the target before the policy check so a stale picker fails fast.
    board_repo = BoardRepository(db)
    board = board_repo.get_board_by_id(board_id)
    if board is None or board.project_id != project_id:
        raise InvalidPlanTarget()
    column = board_repo.get_column_by_id(column_id)
    if column is None or column.board_id != board_id:
        raise InvalidPlanTarget()

    project = ProjectRepository(db).get_by_id(project_id)
    assert project is not None
    workspace = WorkspaceRepository(db).get_by_id(project.workspace_id)
    assert workspace is not None

    prior_request_id = plan.approval_request_id
    approved_already = False
    if prior_request_id is not None:
        prior = ApprovalRepository(db).get_request_by_id(prior_request_id)
        approved_already = prior is not None and prior.status == RequestStatus.APPROVED

    if not approved_already:
        outcome, request_id = check_policy(
            db,
            RiskClass.INTERNAL_WRITE,
            project_id,
            actor_user_id,
            {"kind": "task_plan_apply", "plan_id": str(plan_id)},
            workspace.id,
            workspace.organization_id,
            settings=settings,
        )
        if outcome == PolicyCheckOutcome.BLOCKED_PENDING_APPROVAL:
            repo.set_plan_status(plan_id, TaskPlanStatus.PROPOSED, approval_request_id=request_id)
            db.commit()
            return ApplyPlanResult(plan=None, blocked_approval_request_id=request_id)
        if outcome == PolicyCheckOutcome.BLOCKED_UNCONDITIONALLY:
            raise PlanNotProposed()

    created: list[uuid.UUID] = []
    for entry in repo.list_entries(plan_id):
        if entry.removed:
            continue
        task = create_task(
            db,
            reporter_id=actor_user_id,
            project_id=project_id,
            board_id=board_id,
            column_id=column_id,
            title=entry.title,
            description=entry.description,
            priority=entry.priority,
        )
        repo.add_spec_ref(task.id, plan.specification_id)
        repo.update_entry(entry.id, created_task_id=task.id)
        created.append(task.id)

    repo.set_plan_status(
        plan_id, TaskPlanStatus.APPLIED, applied_by=actor_user_id, board_id=board_id, column_id=column_id
    )
    db.commit()
    return ApplyPlanResult(plan=repo.get_plan(plan_id), created_task_ids=created)
