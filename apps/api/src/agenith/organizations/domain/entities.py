from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class Organization:
    """Organization domain entity (framework-free).

    Represents an organization as the top-level tenancy container.
    Immutable per Constitution VII.
    """

    id: uuid.UUID
    name: str
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime
