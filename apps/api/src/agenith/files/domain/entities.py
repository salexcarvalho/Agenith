from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class FileAttachment:
    """A file uploaded to Project-scoped storage (framework-free, feature 008)."""

    id: uuid.UUID
    organization_id: uuid.UUID
    project_id: uuid.UUID
    original_filename: str
    storage_key: str
    content_type: str
    size_bytes: int
    uploaded_by: uuid.UUID
    created_at: datetime
    upload_confirmed_at: datetime | None
    deleted_at: datetime | None
    deleted_by: uuid.UUID | None
    purged_at: datetime | None
