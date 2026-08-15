"""Delete File application service (feature 008, US3, T037).

Immediate soft-delete only — no synchronous storage call (research.md Decision 4). Physical
removal happens later via `purge_expired.py`.
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.files.domain.entities import FileAttachment
from agenith.files.domain.errors import FileNotFound
from agenith.files.infrastructure.repository import FileRepository


def delete_file(db: DbSession, actor_user_id: uuid.UUID, file_id: uuid.UUID) -> FileAttachment:
    """Raises:
        FileNotFound: If the file does not exist or is already deleted.
    """
    repo = FileRepository(db)
    existing = repo.get_by_id(file_id)
    if existing is None or existing.deleted_at is not None:
        raise FileNotFound(f"FileAttachment {file_id} not found or already deleted")

    deleted = repo.soft_delete(file_id, deleted_by=actor_user_id)
    assert deleted is not None
    return deleted
