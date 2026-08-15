"""Purge Expired application service (feature 008, US3, T038).

Periodic-invocation function (no scheduler infrastructure in this codebase yet —
research.md Decision 4; documented operationally in docs/architecture/, T042). Removes the
underlying storage object for every soft-deleted FileAttachment past the retention window
and marks it purged. Recently-deleted files (within the window) are left untouched.
"""

from __future__ import annotations

from sqlalchemy.orm import Session as DbSession

from agenith.files.infrastructure.repository import FileRepository
from agenith.storage.port import StoragePort


def purge_expired(db: DbSession, storage: StoragePort) -> int:
    """Returns the number of FileAttachments purged."""
    repo = FileRepository(db)
    eligible = repo.list_purge_eligible()
    for file_attachment in eligible:
        storage.delete(file_attachment.storage_key)
        repo.mark_purged(file_attachment.id)
    return len(eligible)
