from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Workspace:
    """Workspace domain entity (framework-free).

    Represents a workspace within an organization.
    Immutable per Constitution VII.
    """

    id: uuid.UUID
    organization_id: uuid.UUID
    name: str
    is_default: bool
    archived_at: datetime | None
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime

    def is_active(self) -> bool:
        """Return True if the workspace is not archived."""
        return self.archived_at is None
