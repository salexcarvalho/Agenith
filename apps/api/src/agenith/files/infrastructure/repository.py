"""FileAttachment repository (CRUD, valid-listing filter, purge-eligibility query)."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy.orm import Session as DbSession

from agenith.files.domain.entities import FileAttachment
from agenith.files.infrastructure.models import FileAttachmentModel

PURGE_RETENTION_WINDOW = timedelta(days=30)


class FileRepository:
    """Repository for FileAttachment persistence."""

    def __init__(self, db: DbSession):
        self.db = db

    def create_pending(
        self,
        id: uuid.UUID,
        organization_id: uuid.UUID,
        project_id: uuid.UUID,
        original_filename: str,
        storage_key: str,
        content_type: str,
        size_bytes: int,
        uploaded_by: uuid.UUID,
    ) -> FileAttachment:
        model = FileAttachmentModel(
            id=id,
            organization_id=organization_id,
            project_id=project_id,
            original_filename=original_filename,
            storage_key=storage_key,
            content_type=content_type,
            size_bytes=size_bytes,
            uploaded_by=uploaded_by,
        )
        self.db.add(model)
        self.db.flush()
        return self._to_entity(model)

    def get_by_id(self, file_id: uuid.UUID) -> FileAttachment | None:
        model = self.db.query(FileAttachmentModel).filter_by(id=file_id).first()
        return self._to_entity(model) if model is not None else None

    def confirm_upload(self, file_id: uuid.UUID, actual_size_bytes: int) -> FileAttachment | None:
        model = self.db.query(FileAttachmentModel).filter_by(id=file_id).first()
        if model is None:
            return None
        model.size_bytes = actual_size_bytes
        model.upload_confirmed_at = datetime.now(UTC)
        self.db.flush()
        return self._to_entity(model)

    def list_valid_for_project(self, project_id: uuid.UUID) -> list[FileAttachment]:
        models = (
            self.db.query(FileAttachmentModel)
            .filter(
                FileAttachmentModel.project_id == project_id,
                FileAttachmentModel.upload_confirmed_at.is_not(None),
                FileAttachmentModel.deleted_at.is_(None),
            )
            .order_by(FileAttachmentModel.created_at.asc())
            .all()
        )
        return [self._to_entity(m) for m in models]

    def soft_delete(self, file_id: uuid.UUID, deleted_by: uuid.UUID) -> FileAttachment | None:
        model = self.db.query(FileAttachmentModel).filter_by(id=file_id).first()
        if model is None:
            return None
        model.deleted_at = datetime.now(UTC)
        model.deleted_by = deleted_by
        self.db.flush()
        return self._to_entity(model)

    def list_purge_eligible(self) -> list[FileAttachment]:
        cutoff = datetime.now(UTC) - PURGE_RETENTION_WINDOW
        models = (
            self.db.query(FileAttachmentModel)
            .filter(
                FileAttachmentModel.deleted_at.is_not(None),
                FileAttachmentModel.deleted_at < cutoff,
                FileAttachmentModel.purged_at.is_(None),
            )
            .all()
        )
        return [self._to_entity(m) for m in models]

    def mark_purged(self, file_id: uuid.UUID) -> None:
        model = self.db.query(FileAttachmentModel).filter_by(id=file_id).first()
        if model is not None:
            model.purged_at = datetime.now(UTC)
            self.db.flush()

    @staticmethod
    def _to_entity(model: FileAttachmentModel) -> FileAttachment:
        return FileAttachment(
            id=model.id,
            organization_id=model.organization_id,
            project_id=model.project_id,
            original_filename=model.original_filename,
            storage_key=model.storage_key,
            content_type=model.content_type,
            size_bytes=model.size_bytes,
            uploaded_by=model.uploaded_by,
            created_at=model.created_at,
            upload_confirmed_at=model.upload_confirmed_at,
            deleted_at=model.deleted_at,
            deleted_by=model.deleted_by,
            purged_at=model.purged_at,
        )
