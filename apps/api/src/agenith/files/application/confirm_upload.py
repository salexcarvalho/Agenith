"""Confirm Upload application service (feature 008, US1, T025).

Sets `upload_confirmed_at`, re-validating the actual uploaded size against the configured
global maximum — a defense against a client that lied about size_bytes in the original
upload-request (data-model.md).
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.config import Settings
from agenith.files.domain.entities import FileAttachment
from agenith.files.domain.errors import FileNotFound, FileTooLarge
from agenith.files.infrastructure.repository import FileRepository


def confirm_upload(
    db: DbSession,
    settings: Settings,
    file_id: uuid.UUID,
    actual_size_bytes: int | None = None,
) -> FileAttachment:
    """Raises:
        FileNotFound: If no pending FileAttachment exists for file_id.
        FileTooLarge: If the (re-validated) actual size exceeds the configured maximum.
    """
    repo = FileRepository(db)
    existing = repo.get_by_id(file_id)
    if existing is None:
        raise FileNotFound(f"FileAttachment {file_id} not found")

    final_size = actual_size_bytes if actual_size_bytes is not None else existing.size_bytes
    if final_size > settings.STORAGE_MAX_UPLOAD_SIZE_BYTES:
        raise FileTooLarge(f"actual size_bytes {final_size} exceeds configured maximum")

    confirmed = repo.confirm_upload(file_id, actual_size_bytes=final_size)
    assert confirmed is not None
    return confirmed
