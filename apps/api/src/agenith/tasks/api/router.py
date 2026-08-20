"""Tasks API routes (feature 007).

All endpoints require a valid session plus a capability check against 004's extended
capability matrix. Unauthorized requests get 404 (non-enumeration, FR-019), including
when the caller has Project membership but lacks the specific capability, per
contracts/boards-tasks-api.md's discipline (mirrors 006's precedent). The sole exception
is comment edit/delete, where a non-author gets 403 (they already know the comment
exists; only authorship is being enforced) — matching 006's pattern exactly.
"""

from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from agenith.ai.domain.errors import ProviderCallFailed
from agenith.boards.infrastructure.repository import BoardRepository
from agenith.ideas.domain.errors import IdeaNotFound as SpecIdeaNotFound
from agenith.ideas.domain.errors import NoModelConfiguredForIdea
from agenith.identity.api.dependencies import get_current_session, get_db, get_settings_dep
from agenith.identity.domain.entities import Session as SessionEntity
from agenith.memberships.domain.capability_matrix import Capability, has_capability
from agenith.memberships.infrastructure.repository import MembershipRepository
from agenith.tasks.application.add_comment import add_comment as add_comment_service
from agenith.tasks.application.apply_task_plan import apply_task_plan
from agenith.tasks.application.create_task import create_task as create_task_service
from agenith.tasks.application.declare_dependency import (
    declare_dependency as declare_dependency_service,
)
from agenith.tasks.application.delete_comment import delete_comment as delete_comment_service
from agenith.tasks.application.dismiss_task_plan import dismiss_task_plan
from agenith.tasks.application.edit_comment import edit_comment as edit_comment_service
from agenith.tasks.application.generate_task_plan import generate_task_plan
from agenith.tasks.application.get_activity_history import get_activity_history
from agenith.tasks.application.manage_checklist import (
    add_checklist_item as add_checklist_item_service,
)
from agenith.tasks.application.manage_checklist import (
    update_checklist_item as update_checklist_item_service,
)
from agenith.tasks.application.move_task import move_task as move_task_service
from agenith.tasks.application.review_task_plan import (
    TaskPlanView,
    edit_plan_entry,
    get_plan_view,
    list_plans_for_idea,
)
from agenith.tasks.application.update_task import update_task as update_task_service
from agenith.tasks.domain.branch_name import branch_suggestion
from agenith.tasks.domain.entities import Task
from agenith.tasks.domain.errors import (
    ChecklistItemNotFound,
    CommentNotFound,
    CrossProjectIdeaLink,
    DependencyCycle,
    InvalidPlanOutput,
    InvalidPlanTarget,
    InvalidSchedule,
    NoCurrentSpecification,
    NotCommentAuthor,
    PlanEntryNotFound,
    PlanGenerationRunning,
    PlanNotFound,
    PlanNotProposed,
    StalePosition,
    TaskNotFound,
    TaskTitleInvalid,
    WipLimitExceeded,
)
from agenith.tasks.infrastructure.repository import TaskRepository

router = APIRouter(tags=["tasks"])


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": {"code": "not_found"}})


def _forbidden(code: str = "forbidden") -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail={"error": {"code": code}})


def _require_project_capability(
    membership_repo: MembershipRepository, user_id: UUID, project_id: UUID, capability: Capability
) -> None:
    membership = membership_repo.get_project_membership(user_id, project_id)
    if membership is None:
        raise _not_found()
    if not has_capability("project", membership.role, capability):
        raise _not_found()


def _get_task_or_404(repo: TaskRepository, task_id: UUID) -> Task:
    task = repo.get_task_by_id(task_id)
    if task is None:
        raise _not_found()
    return task


# ---------------------------------------------------------------------------
# Create / read / update (US2, US5)
# ---------------------------------------------------------------------------


class CreateTaskRequest(BaseModel):
    column_id: UUID
    title: str = Field(..., min_length=1, max_length=200)
    description: str | None = None
    priority: str | None = None
    assignee_ids: list[UUID] | None = None
    due_date: date | None = None
    labels: list[str] | None = None
    idea_id: UUID | None = None


class TaskResponse(BaseModel):
    id: UUID
    project_id: UUID
    board_id: UUID
    column_id: UUID
    title: str
    description: str | None
    priority: str | None
    due_date: date | None
    labels: list[str]
    task_type: str
    idea_id: UUID | None
    position: str
    reporter_id: UUID
    assignee_ids: list[UUID]
    created_at: datetime
    updated_at: datetime
    start_date: date | None
    estimate_days: float | None
    milestone: bool
    progress: int
    branch_suggestion: str

    @staticmethod
    def from_entity(task: Task) -> TaskResponse:
        return TaskResponse(
            id=task.id,
            project_id=task.project_id,
            board_id=task.board_id,
            column_id=task.column_id,
            title=task.title,
            description=task.description,
            priority=task.priority,
            due_date=task.due_date,
            labels=task.labels,
            task_type=task.task_type,
            idea_id=task.idea_id,
            position=task.position,
            reporter_id=task.reporter_id,
            assignee_ids=task.assignee_ids,
            created_at=task.created_at,
            updated_at=task.updated_at,
            start_date=task.start_date,
            estimate_days=task.estimate_days,
            milestone=task.milestone,
            progress=task.progress,
            branch_suggestion=branch_suggestion(task.id, task.title),
        )


@router.post("/boards/{board_id}/tasks", status_code=status.HTTP_201_CREATED)
def create_task_route(
    board_id: UUID,
    body: CreateTaskRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> TaskResponse:
    board_repo = BoardRepository(db)
    board = board_repo.get_board_by_id(board_id)
    if board is None:
        raise _not_found()

    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, board.project_id, Capability.TASK_CREATE)

    try:
        task = create_task_service(
            db=db,
            reporter_id=session.user_id,
            project_id=board.project_id,
            board_id=board_id,
            column_id=body.column_id,
            title=body.title,
            description=body.description,
            priority=body.priority,
            assignee_ids=body.assignee_ids,
            due_date=body.due_date,
            labels=body.labels,
            idea_id=body.idea_id,
        )
    except TaskTitleInvalid as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)) from None
    except InvalidSchedule:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "invalid_schedule"}}
        ) from None
    except CrossProjectIdeaLink:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": {"code": "cross_project_idea_link"}},
        ) from None

    return TaskResponse.from_entity(task)


@router.get("/boards/{board_id}/tasks")
def list_board_tasks_route(
    board_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> list[TaskResponse]:
    board = BoardRepository(db).get_board_by_id(board_id)
    if board is None:
        raise _not_found()

    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, board.project_id) is None:
        raise _not_found()

    tasks = TaskRepository(db).list_tasks_for_board(board_id)
    return [TaskResponse.from_entity(task) for task in tasks]


class BoardDependencyEdge(BaseModel):
    blocking_task_id: UUID
    blocked_task_id: UUID


class BoardDependenciesResponse(BaseModel):
    edges: list[BoardDependencyEdge]


@router.get("/boards/{board_id}/dependencies")
def list_board_dependencies_route(
    board_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> BoardDependenciesResponse:
    """Feature 035 — bulk dependency edges restricted to this board's tasks (Gantt read)."""
    from sqlalchemy import select

    from agenith.tasks.infrastructure.models import TaskDependencyModel, TaskModel

    board = BoardRepository(db).get_board_by_id(board_id)
    if board is None:
        raise _not_found()
    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, board.project_id) is None:
        raise _not_found()

    board_task_ids = select(TaskModel.id).where(TaskModel.board_id == board_id)
    rows = db.execute(
        select(TaskDependencyModel.blocking_task_id, TaskDependencyModel.blocked_task_id).where(
            TaskDependencyModel.blocking_task_id.in_(board_task_ids),
            TaskDependencyModel.blocked_task_id.in_(board_task_ids),
        )
    ).all()
    return BoardDependenciesResponse(
        edges=[BoardDependencyEdge(blocking_task_id=row[0], blocked_task_id=row[1]) for row in rows]
    )


@router.get("/tasks/{task_id}")
def get_task_route(
    task_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> TaskResponse:
    task = _get_task_or_404(TaskRepository(db), task_id)

    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, task.project_id) is None:
        raise _not_found()

    return TaskResponse.from_entity(task)


class UpdateTaskRequest(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = None
    priority: str | None = None
    assignee_ids: list[UUID] | None = None
    due_date: date | None = None
    labels: list[str] | None = None
    start_date: date | None = None
    estimate_days: float | None = None
    milestone: bool | None = None
    progress: int | None = Field(None, ge=0, le=100)


@router.patch("/tasks/{task_id}")
def update_task_route(
    task_id: UUID,
    body: UpdateTaskRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> TaskResponse:
    task = _get_task_or_404(TaskRepository(db), task_id)

    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, task.project_id, Capability.TASK_EDIT)

    fields_set = body.model_fields_set
    try:
        updated = update_task_service(
            db=db,
            task_id=task_id,
            title=body.title,
            description=body.description,
            description_provided="description" in fields_set,
            priority=body.priority,
            priority_provided="priority" in fields_set,
            due_date=body.due_date,
            due_date_provided="due_date" in fields_set,
            labels=body.labels,
            labels_provided="labels" in fields_set,
            assignee_ids=body.assignee_ids,
            assignee_ids_provided="assignee_ids" in fields_set,
            start_date=body.start_date,
            start_date_provided="start_date" in fields_set,
            estimate_days=body.estimate_days,
            estimate_days_provided="estimate_days" in fields_set,
            milestone=body.milestone,
            progress=body.progress,
        )
    except TaskTitleInvalid as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e)) from None
    except InvalidSchedule:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "invalid_schedule"}}
        ) from None
    except TaskNotFound:
        raise _not_found() from None

    return TaskResponse.from_entity(updated)


# ---------------------------------------------------------------------------
# Move (US3)
# ---------------------------------------------------------------------------


class MoveTaskRequest(BaseModel):
    column_id: UUID
    position: str


class MoveTaskResponse(BaseModel):
    id: UUID
    column_id: UUID
    position: str


@router.post("/tasks/{task_id}/move")
def move_task_route(
    task_id: UUID,
    body: MoveTaskRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> MoveTaskResponse:
    task = _get_task_or_404(TaskRepository(db), task_id)

    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, task.project_id, Capability.TASK_MOVE)

    try:
        moved = move_task_service(
            db=db,
            actor_user_id=session.user_id,
            task_id=task_id,
            new_column_id=body.column_id,
            new_position=body.position,
        )
    except TaskNotFound:
        raise _not_found() from None
    except WipLimitExceeded as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": {"code": "wip_limit_exceeded", "limit": e.limit}},
        ) from None
    except StalePosition:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": {"code": "stale_position"}},
        ) from None

    return MoveTaskResponse(id=moved.id, column_id=moved.column_id, position=moved.position)


# ---------------------------------------------------------------------------
# Checklist (US4)
# ---------------------------------------------------------------------------


class AddChecklistItemRequest(BaseModel):
    text: str = Field(..., min_length=1)


class ChecklistItemResponse(BaseModel):
    id: UUID
    text: str
    completed: bool
    position: str


class ChecklistListResponse(BaseModel):
    items: list[ChecklistItemResponse]


@router.get("/tasks/{task_id}/checklist")
def list_checklist_items_route(
    task_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> ChecklistListResponse:
    task = _get_task_or_404(TaskRepository(db), task_id)
    if MembershipRepository(db).get_project_membership(session.user_id, task.project_id) is None:
        raise _not_found()
    items = TaskRepository(db).list_checklist_items_for_task(task_id)
    return ChecklistListResponse(
        items=[ChecklistItemResponse(id=i.id, text=i.text, completed=i.completed, position=i.position) for i in items]
    )


@router.post("/tasks/{task_id}/checklist", status_code=status.HTTP_201_CREATED)
def add_checklist_item_route(
    task_id: UUID,
    body: AddChecklistItemRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> ChecklistItemResponse:
    task = _get_task_or_404(TaskRepository(db), task_id)

    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, task.project_id, Capability.TASK_EDIT)

    item = add_checklist_item_service(db=db, task_id=task_id, text=body.text)
    return ChecklistItemResponse(
        id=item.id, text=item.text, completed=item.completed, position=item.position
    )


class UpdateChecklistItemRequest(BaseModel):
    text: str | None = None
    completed: bool | None = None
    position: str | None = None


@router.patch("/tasks/{task_id}/checklist/{item_id}")
def update_checklist_item_route(
    task_id: UUID,
    item_id: UUID,
    body: UpdateChecklistItemRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> ChecklistItemResponse:
    task = _get_task_or_404(TaskRepository(db), task_id)

    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, task.project_id, Capability.TASK_EDIT)

    try:
        item = update_checklist_item_service(
            db=db, item_id=item_id, text=body.text, completed=body.completed, position=body.position
        )
    except ChecklistItemNotFound:
        raise _not_found() from None

    return ChecklistItemResponse(
        id=item.id, text=item.text, completed=item.completed, position=item.position
    )


# ---------------------------------------------------------------------------
# Comments (US4)
# ---------------------------------------------------------------------------


class AddCommentRequest(BaseModel):
    body: str = Field(..., min_length=1)


class CommentResponse(BaseModel):
    id: UUID
    task_id: UUID
    author_user_id: UUID
    body: str
    created_at: datetime
    edited_at: datetime | None = None
    deleted_at: datetime | None = None


class CommentListResponse(BaseModel):
    comments: list[CommentResponse]


@router.get("/tasks/{task_id}/comments")
def list_comments_route(
    task_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> CommentListResponse:
    task = _get_task_or_404(TaskRepository(db), task_id)
    if MembershipRepository(db).get_project_membership(session.user_id, task.project_id) is None:
        raise _not_found()
    comments = TaskRepository(db).list_comments_for_task(task_id)
    return CommentListResponse(
        comments=[CommentResponse(
            id=c.id, task_id=c.task_id, author_user_id=c.author_user_id, body=c.body,
            created_at=c.created_at, edited_at=c.edited_at, deleted_at=c.deleted_at,
        ) for c in comments]
    )


@router.post("/tasks/{task_id}/comments", status_code=status.HTTP_201_CREATED)
def add_comment_route(
    task_id: UUID,
    body: AddCommentRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> CommentResponse:
    task = _get_task_or_404(TaskRepository(db), task_id)

    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, task.project_id, Capability.TASK_COMMENT)

    comment = add_comment_service(db=db, actor_user_id=session.user_id, task_id=task_id, body=body.body)
    return CommentResponse(
        id=comment.id,
        task_id=comment.task_id,
        author_user_id=comment.author_user_id,
        body=comment.body,
        created_at=comment.created_at,
    )


class EditCommentRequest(BaseModel):
    body: str = Field(..., min_length=1)


@router.patch("/tasks/{task_id}/comments/{comment_id}")
def edit_comment_route(
    task_id: UUID,
    comment_id: UUID,
    body: EditCommentRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> CommentResponse:
    task = _get_task_or_404(TaskRepository(db), task_id)

    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, task.project_id) is None:
        raise _not_found()

    try:
        comment = edit_comment_service(
            db=db, actor_user_id=session.user_id, comment_id=comment_id, body=body.body
        )
    except CommentNotFound:
        raise _not_found() from None
    except NotCommentAuthor:
        raise _forbidden() from None

    return CommentResponse(
        id=comment.id,
        task_id=comment.task_id,
        author_user_id=comment.author_user_id,
        body=comment.body,
        created_at=comment.created_at,
        edited_at=comment.edited_at,
        deleted_at=comment.deleted_at,
    )


class DeleteCommentResponse(BaseModel):
    status: str = "deleted"


@router.delete("/tasks/{task_id}/comments/{comment_id}")
def delete_comment_route(
    task_id: UUID,
    comment_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> DeleteCommentResponse:
    task = _get_task_or_404(TaskRepository(db), task_id)

    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, task.project_id) is None:
        raise _not_found()

    try:
        delete_comment_service(db=db, actor_user_id=session.user_id, comment_id=comment_id)
    except CommentNotFound:
        raise _not_found() from None
    except NotCommentAuthor:
        raise _forbidden() from None

    return DeleteCommentResponse()


# ---------------------------------------------------------------------------
# Dependencies (US4)
# ---------------------------------------------------------------------------


class DeclareDependencyRequest(BaseModel):
    blocked_task_id: UUID


class DependencyResponse(BaseModel):
    id: UUID
    blocking_task_id: UUID
    blocked_task_id: UUID


class DependencyListResponse(BaseModel):
    dependencies: list[DependencyResponse]


@router.get("/tasks/{task_id}/dependencies")
def list_dependencies_route(
    task_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> DependencyListResponse:
    task = _get_task_or_404(TaskRepository(db), task_id)
    if MembershipRepository(db).get_project_membership(session.user_id, task.project_id) is None:
        raise _not_found()
    dependencies = TaskRepository(db).list_dependencies_for_task(task_id)
    return DependencyListResponse(
        dependencies=[DependencyResponse(
            id=d.id, blocking_task_id=d.blocking_task_id, blocked_task_id=d.blocked_task_id,
        ) for d in dependencies]
    )


@router.post("/tasks/{task_id}/dependencies", status_code=status.HTTP_201_CREATED)
def declare_dependency_route(
    task_id: UUID,
    body: DeclareDependencyRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> DependencyResponse:
    task = _get_task_or_404(TaskRepository(db), task_id)

    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, task.project_id, Capability.TASK_EDIT)

    try:
        dependency = declare_dependency_service(
            db=db,
            actor_user_id=session.user_id,
            project_id=task.project_id,
            blocking_task_id=task_id,
            blocked_task_id=body.blocked_task_id,
        )
    except DependencyCycle:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": {"code": "dependency_cycle"}},
        ) from None

    return DependencyResponse(
        id=dependency.id,
        blocking_task_id=dependency.blocking_task_id,
        blocked_task_id=dependency.blocked_task_id,
    )


# ---------------------------------------------------------------------------
# Activity history (US4)
# ---------------------------------------------------------------------------


class ActivityEventResponse(BaseModel):
    type: str
    actor_user_id: UUID
    timestamp: datetime
    data: dict


class ActivityHistoryResponse(BaseModel):
    events: list[ActivityEventResponse]


@router.get("/tasks/{task_id}/activity")
def get_activity_route(
    task_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> ActivityHistoryResponse:
    task = _get_task_or_404(TaskRepository(db), task_id)

    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, task.project_id) is None:
        raise _not_found()

    events = get_activity_history(db=db, task_id=task_id)
    return ActivityHistoryResponse(
        events=[
            ActivityEventResponse(
                type=e.type, actor_user_id=e.actor_user_id, timestamp=e.timestamp, data=e.data
            )
            for e in events
        ]
    )


# --- Task plans (feature 031) ---


class TaskPlanEntryResponse(BaseModel):
    id: UUID
    position: int
    title: str
    description: str
    priority: str | None
    removed: bool
    created_task_id: UUID | None


class TaskPlanResponse(BaseModel):
    id: UUID
    specification_id: UUID
    run_id: UUID
    status: str
    generated_by: UUID
    applied_by: UUID | None
    board_id: UUID | None
    column_id: UUID | None
    approval_request_id: UUID | None
    created_at: datetime
    entries: list[TaskPlanEntryResponse]


def _plan_response(view: TaskPlanView) -> TaskPlanResponse:
    return TaskPlanResponse(
        id=view.plan.id, specification_id=view.plan.specification_id, run_id=view.plan.run_id,
        status=view.plan.status, generated_by=view.plan.generated_by, applied_by=view.plan.applied_by,
        board_id=view.plan.board_id, column_id=view.plan.column_id,
        approval_request_id=view.plan.approval_request_id, created_at=view.plan.created_at,
        entries=[
            TaskPlanEntryResponse(
                id=e.id, position=e.position, title=e.title, description=e.description,
                priority=e.priority, removed=e.removed, created_task_id=e.created_task_id,
            )
            for e in view.entries
        ],
    )


def _plan_conflict(code: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail={"error": {"code": code}})


@router.post(
    "/projects/{project_id}/ideas/{idea_id}/task-plans", status_code=status.HTTP_201_CREATED
)
def generate_task_plan_route(
    project_id: UUID,
    idea_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
    settings=Depends(get_settings_dep),
) -> TaskPlanResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.TASK_CREATE)
    try:
        plan = generate_task_plan(
            db, settings.AI_CREDENTIAL_ENCRYPTION_KEY, session.user_id, project_id, idea_id
        )
    except SpecIdeaNotFound:
        raise _not_found() from None
    except NoCurrentSpecification:
        raise _plan_conflict("no_current_specification") from None
    except PlanGenerationRunning:
        raise _plan_conflict("plan_generation_running") from None
    except NoModelConfiguredForIdea:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": {"code": "no_model_configured"}},
        ) from None
    except InvalidPlanOutput:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": {"code": "invalid_model_output"}},
        ) from None
    except ProviderCallFailed:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail={"error": {"code": "provider_call_failed"}},
        ) from None
    return _plan_response(get_plan_view(db, project_id, plan.id))


@router.get("/projects/{project_id}/ideas/{idea_id}/task-plans")
def list_task_plans_route(
    project_id: UUID,
    idea_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> list[TaskPlanResponse]:
    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, project_id) is None:
        raise _not_found()
    return [_plan_response(v) for v in list_plans_for_idea(db, project_id, idea_id)]


@router.get("/projects/{project_id}/task-plans/{plan_id}")
def get_task_plan_route(
    project_id: UUID,
    plan_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> TaskPlanResponse:
    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, project_id) is None:
        raise _not_found()
    try:
        view = get_plan_view(db, project_id, plan_id)
    except PlanNotFound:
        raise _not_found() from None
    return _plan_response(view)


class EditPlanEntryRequest(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=140)
    description: str | None = Field(default=None, min_length=1)
    priority: str | None = Field(default=None, pattern="^(LOW|MEDIUM|HIGH)$")
    removed: bool | None = None


@router.patch("/projects/{project_id}/task-plans/{plan_id}/entries/{entry_id}")
def edit_task_plan_entry_route(
    project_id: UUID,
    plan_id: UUID,
    entry_id: UUID,
    body: EditPlanEntryRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> TaskPlanEntryResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.TASK_CREATE)
    try:
        entry = edit_plan_entry(
            db, project_id, plan_id, entry_id, body.title, body.description, body.priority, body.removed
        )
    except (PlanNotFound, PlanEntryNotFound):
        raise _not_found() from None
    except PlanNotProposed:
        raise _plan_conflict("plan_not_proposed") from None
    return TaskPlanEntryResponse(
        id=entry.id, position=entry.position, title=entry.title, description=entry.description,
        priority=entry.priority, removed=entry.removed, created_task_id=entry.created_task_id,
    )


class ApplyTaskPlanRequest(BaseModel):
    board_id: UUID
    column_id: UUID


class ApplyTaskPlanResponse(BaseModel):
    created_task_ids: list[UUID]
    plan: TaskPlanResponse


@router.post("/projects/{project_id}/task-plans/{plan_id}/apply")
def apply_task_plan_route(
    project_id: UUID,
    plan_id: UUID,
    body: ApplyTaskPlanRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
    settings=Depends(get_settings_dep),
):
    membership_repo = MembershipRepository(db)
    # Capability required at apply time (the 029 FR-017 discipline).
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.TASK_CREATE)
    try:
        result = apply_task_plan(
            db, session.user_id, project_id, plan_id, body.board_id, body.column_id, settings
        )
    except PlanNotFound:
        raise _not_found() from None
    except PlanNotProposed:
        raise _plan_conflict("plan_not_proposed") from None
    except InvalidPlanTarget:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": {"code": "invalid_target"}},
        ) from None

    if result.blocked_approval_request_id is not None:
        return JSONResponse(
            status_code=status.HTTP_202_ACCEPTED,
            content={"approval_request_id": str(result.blocked_approval_request_id)},
        )
    return ApplyTaskPlanResponse(
        created_task_ids=result.created_task_ids,
        plan=_plan_response(get_plan_view(db, project_id, plan_id)),
    )


@router.post("/projects/{project_id}/task-plans/{plan_id}/dismiss")
def dismiss_task_plan_route(
    project_id: UUID,
    plan_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> TaskPlanResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.TASK_CREATE)
    try:
        dismiss_task_plan(db, project_id, plan_id)
    except PlanNotFound:
        raise _not_found() from None
    except PlanNotProposed:
        raise _plan_conflict("plan_not_proposed") from None
    return _plan_response(get_plan_view(db, project_id, plan_id))
