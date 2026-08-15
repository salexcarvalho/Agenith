"""Request Download application service (feature 008, US2, T031).

Capability (`file:download`) is re-checked fresh by the router on every call — no caching
of a prior authorization decision (FR-006). Only confirmed, non-deleted files are
downloadable.
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.files.domain.entities import FileAttachment
from agenith.files.domain.errors import FileNotFound
from agenith.files.infrastructure.repository import FileRepository
from agenith.storage.port import StoragePort


def request_download(db: DbSession, storage: StoragePort, file_id: uuid.UUID) -> tuple[FileAttachment, str]:
    """Raises:
        FileNotFound: If the file does not exist, is unconfirmed, or is deleted.
    """
    file_attachment = FileRepository(db).get_by_id(file_id)
    if file_attachment is None or file_attachment.upload_confirmed_at is None or file_attachment.deleted_at is not None:
        raise FileNotFound(f"FileAttachment {file_id} not found")

    download_url = storage.presigned_download_url(key=file_attachment.storage_key)
    return file_attachment, download_url
