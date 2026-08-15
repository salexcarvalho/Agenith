from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime

DEFAULT_COLUMN_TEMPLATE = ("Backlog", "To Do", "In Progress", "Review", "Done")


@dataclass(frozen=True)
class Board:
    """A Board within a Project (framework-free, feature 007)."""

    id: uuid.UUID
    project_id: uuid.UUID
    name: str
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class Column:
    """A Column within a Board (framework-free, feature 007)."""

    id: uuid.UUID
    board_id: uuid.UUID
    name: str
    position: str
    wip_limit: int | None
