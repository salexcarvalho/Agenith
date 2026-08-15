"""Assembles a spec-ready context from approved Idea/Task content (feature 015, FR-001/FR-002)."""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.ideas.infrastructure.repository import IdeaRepository
from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType
from agenith.speckit.domain.entities import SpecKitContext
from agenith.speckit.domain.errors import ContentNotApproved
from agenith.speckit.domain.snapshot import is_idea_approved, render_snapshot
from agenith.speckit.infrastructure.repository import SpecKitRepository
from agenith.tasks.infrastructure.repository import TaskRepository


def build_context(
    db: DbSession,
    actor_user_id: uuid.UUID,
    project_id: uuid.UUID,
    idea_ids: list[uuid.UUID],
    task_ids: list[uuid.UUID],
) -> SpecKitContext:
    idea_repo = IdeaRepository(db)
    task_repo = TaskRepository(db)

    ideas = []
    for idea_id in idea_ids:
        idea = idea_repo.get_idea_by_id(idea_id)
        if idea is None or idea.project_id != project_id or not is_idea_approved(idea):
            raise ContentNotApproved(str(idea_id))
        ideas.append(idea)

    tasks = []
    for task_id in task_ids:
        task = task_repo.get_task_by_id(task_id)
        if task is None or task.project_id != project_id:
            raise ContentNotApproved(str(task_id))
        tasks.append(task)

    content_snapshot = render_snapshot(ideas, tasks)
    repo = SpecKitRepository(db)
    context = repo.create_context(project_id=project_id, content_snapshot=content_snapshot, assembled_by=actor_user_id)

    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.SPECKIT_CONTEXT_ASSEMBLED,
        actor_user_id=actor_user_id,
        project_id=project_id,
        event_metadata={"context_id": str(context.id)},
    )
    return context
