"""Create Task application service (feature 007, US2/US5, T031/T054).

Capability (`task:create`) is checked by the router before this is called.
"""

from __future__ import annotations

import uuid
from datetime import date

from sqlalchemy.orm import Session as DbSession

from agenith.ideas.infrastructure.repository import IdeaRepository
from agenith.tasks.domain.entities import Task
from agenith.tasks.domain.errors import CrossProjectIdeaLink, TaskTitleInvalid
from agenith.tasks.domain.ordering import rank_between
from agenith.tasks.infrastructure.repository import TaskRepository

MAX_TITLE_LENGTH = 200


def create_task(
    db: DbSession,
    reporter_id: uuid.UUID,
    project_id: uuid.UUID,
    board_id: uuid.UUID,
    column_id: uuid.UUID,
    title: str,
    description: str | None = None,
    priority: str | None = None,
    assignee_ids: list[uuid.UUID] | None = None,
    due_date: date | None = None,
    labels: list[str] | None = None,
    idea_id: uuid.UUID | None = None,
) -> Task:
    """Create a Task in the given Board/Column, reporter = caller (FR-005).

    Raises:
        TaskTitleInvalid: If title is empty or exceeds MAX_TITLE_LENGTH.
        CrossProjectIdeaLink: If `idea_id` references an Idea in a different Project (FR-014).
    """
    if not title or len(title.strip()) == 0 or len(title) > MAX_TITLE_LENGTH:
        raise TaskTitleInvalid(f"Task title must be 1-{MAX_TITLE_LENGTH} characters")

    if idea_id is not None:
        idea = IdeaRepository(db).get_idea_by_id(idea_id)
        if idea is None or idea.project_id != project_id:
            raise CrossProjectIdeaLink(
                f"Idea {idea_id} does not belong to Project {project_id}"
            )

    repo = TaskRepository(db)
    last_position = repo.get_last_position_in_column(column_id)
    position = rank_between(last_position, None)

    return repo.create_task(
        id=uuid.uuid4(),
        project_id=project_id,
        board_id=board_id,
        column_id=column_id,
        title=title,
        description=description,
        priority=priority,
        due_date=due_date,
        labels=labels,
        idea_id=idea_id,
        position=position,
        reporter_id=reporter_id,
        assignee_ids=assignee_ids,
    )
