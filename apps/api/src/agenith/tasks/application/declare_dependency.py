"""Declare Task dependency application service (feature 007, US4, T049).

Capability (`task:edit`) is checked by the router before this is called.
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.tasks.domain.dependency_graph import would_create_cycle
from agenith.tasks.domain.entities import TaskDependency
from agenith.tasks.domain.errors import DependencyCycle
from agenith.tasks.infrastructure.repository import TaskRepository


def declare_dependency(
    db: DbSession,
    actor_user_id: uuid.UUID,
    project_id: uuid.UUID,
    blocking_task_id: uuid.UUID,
    blocked_task_id: uuid.UUID,
) -> TaskDependency:
    """Declare that `blocking_task_id` blocks `blocked_task_id` (FR-012).

    Raises:
        DependencyCycle: If this edge would create a cycle of any length in the
            Project's dependency graph.
    """
    repo = TaskRepository(db)
    existing_edges = repo.list_dependency_edges_for_project(project_id)

    if would_create_cycle(existing_edges, blocking_task_id, blocked_task_id):
        raise DependencyCycle(
            f"Declaring {blocking_task_id} blocks {blocked_task_id} would create a cycle"
        )

    return repo.create_dependency(
        id=uuid.uuid4(),
        project_id=project_id,
        blocking_task_id=blocking_task_id,
        blocked_task_id=blocked_task_id,
        created_by=actor_user_id,
    )
