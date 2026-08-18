"""Framework-free domain entities for the Brainstorm canvas (feature 009, Constitution VII)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class BrainstormCanvas:
    """One canvas per Project (data-model.md)."""

    id: uuid.UUID
    project_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class BrainstormCard:
    """A positioned card on a canvas, referencing exactly one Idea (006)."""

    id: uuid.UUID
    canvas_id: uuid.UUID
    idea_id: uuid.UUID
    position_x: float
    position_y: float
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime
    ai_validation_ref: uuid.UUID | None
    lane_id: uuid.UUID | None = None


@dataclass(frozen=True)
class BrainstormLane:
    """A named, orderable group on a Brainstorm canvas (feature 028).

    A lane is a named, orderable group scoped to one Project's Brainstorm board.
    Cards may be assigned to at most one lane; unassigned cards appear in the
    default "unassigned" group.
    """

    id: uuid.UUID
    canvas_id: uuid.UUID
    name: str
    position: str
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class BrainstormEdge:
    """A relation between two cards on the same canvas (FR-006/FR-007)."""

    id: uuid.UUID
    canvas_id: uuid.UUID
    from_card_id: uuid.UUID
    to_card_id: uuid.UUID
    created_by: uuid.UUID
    created_at: datetime
