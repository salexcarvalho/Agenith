"""Files API routes (feature 008).

Unauthorized requests get 404 (non-enumeration, FR-007) — including when the caller has
Project membership but lacks the specific capability — for every endpoint EXCEPT delete,
where contracts/files-api.md explicitly specifies 403 for "membership exists but lacks
file:delete capability" (a deliberate deviation from 006/007's blanket 404 policy for this
one endpoint — read literally from this feature's own contract, not assumed).
"""

from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session as DbSession

from agenith.config import Settings
from agenith.files.application.confirm_upload import confirm_upload as confirm_upload_service
from agenith.files.application.delete_file import delete_file as delete_file_service
from agenith.files.application.request_download import request_download as request_download_service
from agenith.files.application.request_upload import request_upload as request_upload_service
from agenith.files.domain.entities import FileAttachment
from agenith.files.domain.errors import DisallowedContentType, FileNotFound, FileTooLarge
from agenith.files.infrastructure.repository import FileRepository
from agenith.identity.api.dependencies import get_current_session, get_db, get_settings_dep
from agenith.identity.domain.entities import Session as SessionEntity
from agenith.memberships.domain.capability_matrix import Capability, has_capability
from agenith.memberships.infrastructure.repository import MembershipRepository
from agenith.projects.infrastructure.repository import ProjectRepository
from agenith.storage.dependencies import get_storage_port
from agenith.storage.port import StoragePort
from agenith.workspaces.infrastructure.repository import WorkspaceRepository

router = APIRouter(tags=["files"])


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": {"code": "not_found"}})


def _forbidden(code: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail={"error": {"code": code}})


def _require_project_capability(
    membership_repo: MembershipRepository, user_id: uuid.UUID, project_id: uuid.UUID, capability: Capability
) -> None:
    membership = membership_repo.get_project_membership(user_id, project_id)
    if membership is None:
        raise _not_found()
    if not has_capability("project", membership.role, capability):
        raise _not_found()


def _resolve_organization_id(db: DbSession, project_id: uuid.UUID) -> uuid.UUID:
    project = ProjectRepository(db).get_by_id(project_id)
    if project is None:
        raise _not_found()
    workspace = WorkspaceRepository(db).get_by_id(project.workspace_id)
    if workspace is None:
        raise _not_found()
    return workspace.organization_id


class RequestUploadRequest(BaseModel):
    filename: str = Field(..., min_length=1)
    content_type: str = Field(..., min_length=1)
    size_bytes: int = Field(..., ge=0)


class RequestUploadResponse(BaseModel):
    file_id: uuid.UUID
    upload_url: str
    expires_in: int


@router.post("/projects/{project_id}/files/upload-url", status_code=status.HTTP_201_CREATED)
def request_upload_route(
    project_id: uuid.UUID,
    body: RequestUploadRequest,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
    storage: StoragePort = Depends(get_storage_port),
) -> RequestUploadResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.FILE_UPLOAD)
    organization_id = _resolve_organization_id(db, project_id)

    try:
        file_attachment, upload_url = request_upload_service(
            db=db,
            storage=storage,
            settings=settings,
            actor_user_id=session.user_id,
            organization_id=organization_id,
            project_id=project_id,
            original_filename=body.filename,
            content_type=body.content_type,
            size_bytes=body.size_bytes,
        )
    except FileTooLarge:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": {"code": "file_too_large"}},
        ) from None
    except DisallowedContentType:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": {"code": "content_type_not_allowed"}},
        ) from None

    return RequestUploadResponse(
        file_id=file_attachment.id, upload_url=upload_url, expires_in=settings.STORAGE_PRESIGNED_URL_TTL_SECONDS
    )


class ConfirmUploadRequest(BaseModel):
    actual_size_bytes: int | None = Field(default=None, ge=0)


class FileResponse(BaseModel):
    id: uuid.UUID
    original_filename: str
    size_bytes: int
    content_type: str
    uploaded_by: uuid.UUID
    created_at: datetime

    @staticmethod
    def from_entity(f: FileAttachment) -> FileResponse:
        return FileResponse(
            id=f.id,
            original_filename=f.original_filename,
            size_bytes=f.size_bytes,
            content_type=f.content_type,
            uploaded_by=f.uploaded_by,
            created_at=f.created_at,
        )


@router.post("/files/{file_id}/confirm-upload")
def confirm_upload_route(
    file_id: uuid.UUID,
    body: ConfirmUploadRequest,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
) -> FileResponse:
    file_repo = FileRepository(db)
    existing = file_repo.get_by_id(file_id)
    if existing is None or existing.upload_confirmed_at is not None or existing.deleted_at is not None:
        raise _not_found()

    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, existing.project_id, Capability.FILE_UPLOAD)

    try:
        confirmed = confirm_upload_service(
            db=db, settings=settings, file_id=file_id, actual_size_bytes=body.actual_size_bytes
        )
    except FileNotFound:
        raise _not_found() from None
    except FileTooLarge:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"error": {"code": "file_too_large"}},
        ) from None

    return FileResponse.from_entity(confirmed)


class FileListResponse(BaseModel):
    files: list[FileResponse]


@router.get("/projects/{project_id}/files")
def list_project_files_route(
    project_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> FileListResponse:
    membership_repo = MembershipRepository(db)
    # Feature 037 (ADR-0015): listing follows the download capability — every pre-GUEST role
    # has file:download, so this only excludes GUEST; membership alone no longer suffices.
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.FILE_DOWNLOAD)

    files = FileRepository(db).list_valid_for_project(project_id)
    return FileListResponse(files=[FileResponse.from_entity(f) for f in files])


class DownloadUrlResponse(BaseModel):
    download_url: str
    expires_in: int


@router.get("/files/{file_id}/download-url")
def request_download_route(
    file_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
    storage: StoragePort = Depends(get_storage_port),
) -> DownloadUrlResponse:
    file_repo = FileRepository(db)
    existing = file_repo.get_by_id(file_id)
    if existing is None:
        raise _not_found()

    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, existing.project_id, Capability.FILE_DOWNLOAD)

    try:
        _file_attachment, download_url = request_download_service(db=db, storage=storage, file_id=file_id)
    except FileNotFound:
        raise _not_found() from None

    return DownloadUrlResponse(download_url=download_url, expires_in=settings.STORAGE_PRESIGNED_URL_TTL_SECONDS)


class DeleteFileResponse(BaseModel):
    status: str = "deleted"


@router.delete("/files/{file_id}")
def delete_file_route(
    file_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> DeleteFileResponse:
    file_repo = FileRepository(db)
    existing = file_repo.get_by_id(file_id)
    if existing is None or existing.deleted_at is not None:
        raise _not_found()

    membership_repo = MembershipRepository(db)
    membership = membership_repo.get_project_membership(session.user_id, existing.project_id)
    if membership is None:
        raise _not_found()
    if not has_capability("project", membership.role, Capability.FILE_DELETE):
        raise _forbidden("file_delete_forbidden")

    try:
        delete_file_service(db=db, actor_user_id=session.user_id, file_id=file_id)
    except FileNotFound:
        raise _not_found() from None

    return DeleteFileResponse()
