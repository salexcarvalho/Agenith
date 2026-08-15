"""Request Upload application service (feature 008, US1, T024).

Capability (`file:upload`) is checked by the router before this is called. Validates
size/type BEFORE any StoragePort call (FR-003) — no FileAttachment row or presigned URL is
created on rejection.
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.config import Settings
from agenith.files.domain.entities import FileAttachment
from agenith.files.domain.errors import DisallowedContentType, FileTooLarge
from agenith.files.domain.filename_sanitizer import sanitize_filename
from agenith.files.domain.storage_key import build_storage_key
from agenith.files.infrastructure.repository import FileRepository
from agenith.storage.port import StoragePort


def request_upload(
    db: DbSession,
    storage: StoragePort,
    settings: Settings,
    actor_user_id: uuid.UUID,
    organization_id: uuid.UUID,
    project_id: uuid.UUID,
    original_filename: str,
    content_type: str,
    size_bytes: int,
) -> tuple[FileAttachment, str]:
    """Validate, create a pending FileAttachment, and mint a presigned upload URL.

    Raises:
        FileTooLarge: If size_bytes exceeds Settings.STORAGE_MAX_UPLOAD_SIZE_BYTES.
        DisallowedContentType: If content_type is not in Settings' allow-list.

    Returns:
        (FileAttachment, presigned_upload_url)
    """
    if size_bytes > settings.STORAGE_MAX_UPLOAD_SIZE_BYTES:
        raise FileTooLarge(f"size_bytes {size_bytes} exceeds configured maximum")
    if content_type not in settings.storage_allowed_content_types:
        raise DisallowedContentType(f"content_type {content_type!r} is not allowed")

    file_id = uuid.uuid4()
    safe_filename = sanitize_filename(original_filename)
    storage_key = build_storage_key(
        environment=settings.AGENITH_ENV,
        organization_id=organization_id,
        project_id=project_id,
        file_id=file_id,
        safe_filename=safe_filename,
    )

    file_attachment = FileRepository(db).create_pending(
        id=file_id,
        organization_id=organization_id,
        project_id=project_id,
        original_filename=original_filename,
        storage_key=storage_key,
        content_type=content_type,
        size_bytes=size_bytes,
        uploaded_by=actor_user_id,
    )

    upload_url = storage.presigned_upload_url(
        key=storage_key, content_type=content_type, max_size_bytes=settings.STORAGE_MAX_UPLOAD_SIZE_BYTES
    )

    return file_attachment, upload_url
