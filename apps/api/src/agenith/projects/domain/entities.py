from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class ProjectVisibility(str, Enum):
    """Project visibility levels per FR-007, FR-012."""

    PRIVATE = "PRIVATE"
    WORKSPACE = "WORKSPACE"


@dataclass(frozen=True)
class Project:
    """Project domain entity (framework-free).

    Represents a project within a workspace with visibility controls.
    Immutable per Constitution VII.
    """

    id: uuid.UUID
    workspace_id: uuid.UUID
    name: str
    visibility: ProjectVisibility
    archived_at: datetime | None
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime

    def is_active(self) -> bool:
        """Return True if the project is not archived."""
        return self.archived_at is None
