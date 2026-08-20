"""Dismiss a proposed task plan (feature 031, US2). Terminal; creates nothing."""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.tasks.domain.entities import TaskPlanStatus
from agenith.tasks.domain.errors import PlanNotFound, PlanNotProposed
from agenith.tasks.infrastructure.repository import TaskPlanRepository


def dismiss_task_plan(db: DbSession, project_id: uuid.UUID, plan_id: uuid.UUID):
    repo = TaskPlanRepository(db)
    plan = repo.get_plan(plan_id)
    if plan is None or plan.project_id != project_id:
        raise PlanNotFound()
    if plan.status != TaskPlanStatus.PROPOSED:
        raise PlanNotProposed()
    updated = repo.set_plan_status(plan_id, TaskPlanStatus.DISMISSED)
    db.commit()
    return updated
