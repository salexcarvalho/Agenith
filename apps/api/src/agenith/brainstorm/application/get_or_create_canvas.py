"""Get-or-create a Project's canvas (feature 009, US1, T018)."""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.brainstorm.domain.entities import BrainstormCanvas
from agenith.brainstorm.infrastructure.repository import BrainstormRepository


def get_or_create_canvas(db: DbSession, project_id: uuid.UUID) -> BrainstormCanvas:
    """Return the Project's canvas, auto-creating it on first access."""
    repo = BrainstormRepository(db)
    canvas = repo.get_canvas_by_project(project_id)
    if canvas is None:
        canvas = repo.create_canvas(project_id)
    return canvas
