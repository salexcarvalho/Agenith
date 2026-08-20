"""Read plans and edit entries pre-apply (feature 031, US2, FR-005)."""
from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session as DbSession

from agenith.ideas.infrastructure.repository import IdeaSpecificationRepository
from agenith.tasks.domain.entities import TaskPlan, TaskPlanEntry, TaskPlanStatus
from agenith.tasks.domain.errors import PlanEntryNotFound, PlanNotFound, PlanNotProposed
from agenith.tasks.infrastructure.repository import TaskPlanRepository


@dataclass(frozen=True)
class TaskPlanView:
    plan: TaskPlan
    entries: list[TaskPlanEntry]


def get_plan_view(db: DbSession, project_id: uuid.UUID, plan_id: uuid.UUID) -> TaskPlanView:
    repo = TaskPlanRepository(db)
    plan = repo.get_plan(plan_id)
    if plan is None or plan.project_id != project_id:
        raise PlanNotFound()
    return TaskPlanView(plan=plan, entries=repo.list_entries(plan_id))


def list_plans_for_idea(db: DbSession, project_id: uuid.UUID, idea_id: uuid.UUID) -> list[TaskPlanView]:
    spec_repo = IdeaSpecificationRepository(db)
    spec_ids = [v.id for v in spec_repo.list_for_idea(idea_id)]
    repo = TaskPlanRepository(db)
    plans = [p for p in repo.list_plans_for_specifications(spec_ids) if p.project_id == project_id]
    return [TaskPlanView(plan=p, entries=repo.list_entries(p.id)) for p in plans]


def edit_plan_entry(
    db: DbSession,
    project_id: uuid.UUID,
    plan_id: uuid.UUID,
    entry_id: uuid.UUID,
    title: str | None,
    description: str | None,
    priority: str | None,
    removed: bool | None,
) -> TaskPlanEntry:
    repo = TaskPlanRepository(db)
    plan = repo.get_plan(plan_id)
    if plan is None or plan.project_id != project_id:
        raise PlanNotFound()
    if plan.status != TaskPlanStatus.PROPOSED:
        raise PlanNotProposed()
    entry = repo.get_entry(entry_id)
    if entry is None or entry.plan_id != plan_id:
        raise PlanEntryNotFound()

    updated = repo.update_entry(entry_id, title=title, description=description, priority=priority, removed=removed)
    assert updated is not None
    db.commit()
    return updated
