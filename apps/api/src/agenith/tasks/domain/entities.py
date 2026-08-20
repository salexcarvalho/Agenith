from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import date, datetime

DEFAULT_TASK_TYPE = "task"


@dataclass(frozen=True)
class Task:
    """A Task within a Board/Column (framework-free, feature 007)."""

    id: uuid.UUID
    project_id: uuid.UUID
    board_id: uuid.UUID
    column_id: uuid.UUID
    title: str
    description: str | None
    priority: str | None
    due_date: date | None
    labels: list[str]
    task_type: str
    idea_id: uuid.UUID | None
    position: str
    reporter_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    assignee_ids: list[uuid.UUID] = field(default_factory=list)
    # feature 034 — additive schedule fields (Gantt feed; no Kanban behavior change)
    start_date: date | None = None
    estimate_days: float | None = None
    milestone: bool = False
    progress: int = 0


@dataclass(frozen=True)
class TaskChecklistItem:
    id: uuid.UUID
    task_id: uuid.UUID
    text: str
    completed: bool
    position: str
    created_at: datetime


@dataclass(frozen=True)
class TaskComment:
    """A comment on a Task (flat, no threading, feature 007 — mirrors 006's IdeaComment)."""

    id: uuid.UUID
    task_id: uuid.UUID
    author_user_id: uuid.UUID
    body: str
    created_at: datetime
    edited_at: datetime | None
    deleted_at: datetime | None


@dataclass(frozen=True)
class TaskDependency:
    """A directed blocks/blocked-by relationship between two Tasks (feature 007)."""

    id: uuid.UUID
    project_id: uuid.UUID
    blocking_task_id: uuid.UUID
    blocked_task_id: uuid.UUID
    created_by: uuid.UUID
    created_at: datetime


@dataclass(frozen=True)
class TaskAttachmentRef:
    """Inert attachment extensibility point (FR-015, feature 007/008). No rows written here."""

    id: uuid.UUID
    task_id: uuid.UUID
    created_at: datetime


@dataclass(frozen=True)
class TaskGithubRef:
    """Inert GitHub-link extensibility point (FR-015, feature 007/016). No rows written here."""

    id: uuid.UUID
    task_id: uuid.UUID
    created_at: datetime


@dataclass(frozen=True)
class TaskSpecRef:
    """Inert Spec-link extensibility point (FR-015, feature 007/015). No rows written here."""

    id: uuid.UUID
    task_id: uuid.UUID
    created_at: datetime


class TaskPlanStatus:
    """Lifecycle of a TaskPlan (feature 031, data-model.md)."""

    GENERATING = "generating"
    PROPOSED = "proposed"
    APPLIED = "applied"
    SUPERSEDED = "superseded"
    DISMISSED = "dismissed"
    FAILED = "failed"


TASK_PLAN_PRIORITIES: tuple[str, ...] = ("LOW", "MEDIUM", "HIGH")


@dataclass(frozen=True)
class TaskPlan:
    """An AI-proposed set of tasks derived from a current Specification (feature 031).

    Inert until a human applies it (ADR 0013): generating creates no Task; the apply is
    an INTERNAL_WRITE behind 013 and is atomic — everything or nothing."""

    id: uuid.UUID
    project_id: uuid.UUID
    specification_id: uuid.UUID
    run_id: uuid.UUID
    status: str
    generated_by: uuid.UUID
    applied_by: uuid.UUID | None
    board_id: uuid.UUID | None
    column_id: uuid.UUID | None
    approval_request_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class TaskPlanEntry:
    """One proposed task within a plan; editable/removable while the plan is proposed."""

    id: uuid.UUID
    plan_id: uuid.UUID
    position: int
    title: str
    description: str
    priority: str | None
    removed: bool
    created_task_id: uuid.UUID | None
