"""SpecKit Product Integration API routes (feature 015).

Paths reflect the actual `main.py` router-registration convention (no `/api/` prefix — same
correction made by every contract from 009 onward vs. its originally-drafted paths).

404 (non-enumerating) when the caller has no Project access at all (FR-015); 403 when access is
established but the specific `speckit:*` capability is missing (mirrors 006-014's established
authorization-error precedent).
"""
from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from pydantic import BaseModel
from sqlalchemy.orm import Session as DbSession

from agenith.config import Settings
from agenith.identity.api.dependencies import get_current_session, get_db, get_settings_dep
from agenith.identity.domain.entities import Session as SessionEntity
from agenith.memberships.domain.capability_matrix import Capability, has_capability
from agenith.memberships.infrastructure.repository import MembershipRepository
from agenith.speckit.application.accept_draft_suggestion import decide_draft_suggestion
from agenith.speckit.application.build_context import build_context
from agenith.speckit.application.finalize_export import finalize_export_if_approved
from agenith.speckit.application.get_export_history import get_export_history
from agenith.speckit.application.request_draft_assistance import request_draft_assistance
from agenith.speckit.application.request_export import request_export
from agenith.speckit.domain.entities import SpecKitContext, SpecKitDraftSuggestion, SpecKitExport
from agenith.speckit.domain.errors import (
    ContentNotApproved,
    ContextAlreadySubmitted,
    ContextNotFound,
    SuggestionNotFound,
)
from agenith.speckit.infrastructure.repository import SpecKitRepository

router = APIRouter(tags=["speckit"])


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": {"code": "not_found"}})


def _forbidden(code: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail={"error": {"code": code}})


def _require_project_capability(
    membership_repo: MembershipRepository, user_id: uuid.UUID, project_id: uuid.UUID, capability: Capability
):
    membership = membership_repo.get_project_membership(user_id, project_id)
    if membership is None:
        raise _not_found()
    if not has_capability("project", membership.role, capability):
        raise _forbidden(f"{capability.value.replace(':', '_')}_forbidden")
    return membership


class BuildContextRequest(BaseModel):
    idea_ids: list[uuid.UUID] = []
    task_ids: list[uuid.UUID] = []


class ContextResponse(BaseModel):
    id: uuid.UUID
    content_snapshot: str
    assembled_by: uuid.UUID
    created_at: datetime
    submitted_for_export: bool


def _context_response(context: SpecKitContext) -> ContextResponse:
    return ContextResponse(
        id=context.id,
        content_snapshot=context.content_snapshot,
        assembled_by=context.assembled_by,
        created_at=context.created_at,
        submitted_for_export=context.submitted_for_export,
    )


@router.post("/projects/{project_id}/speckit/contexts", status_code=status.HTTP_201_CREATED)
def build_context_route(
    project_id: uuid.UUID,
    body: BuildContextRequest,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> ContextResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.SPECKIT_CONTEXT_MANAGE)

    try:
        context = build_context(db, session.user_id, project_id, body.idea_ids, body.task_ids)
    except ContentNotApproved:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "content_not_approved"}}
        ) from None
    return _context_response(context)


@router.get("/projects/{project_id}/speckit/contexts/{context_id}")
def get_context_route(
    project_id: uuid.UUID,
    context_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> ContextResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.SPECKIT_CONTEXT_MANAGE)

    finalize_export_if_approved(db, context_id)
    repo = SpecKitRepository(db)
    context = repo.get_context_by_id(context_id)
    if context is None or context.project_id != project_id:
        raise _not_found()
    return _context_response(context)


class DraftAssistanceRequest(BaseModel):
    instruction: str


class SuggestionResponse(BaseModel):
    id: uuid.UUID
    suggested_content: str
    status: str


def _suggestion_response(suggestion: SpecKitDraftSuggestion) -> SuggestionResponse:
    return SuggestionResponse(id=suggestion.id, suggested_content=suggestion.suggested_content, status=suggestion.status.value)


@router.post("/projects/{project_id}/speckit/contexts/{context_id}/draft-assistance")
def draft_assistance_route(
    project_id: uuid.UUID,
    context_id: uuid.UUID,
    body: DraftAssistanceRequest,
    response: Response,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
) -> dict:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.SPECKIT_CONTEXT_MANAGE)

    suggestion = request_draft_assistance(
        db, settings.AI_CREDENTIAL_ENCRYPTION_KEY, session.user_id, project_id, context_id, body.instruction
    )
    if suggestion is None:
        response.status_code = status.HTTP_200_OK
        return {"status": "unavailable"}
    response.status_code = status.HTTP_201_CREATED
    return {"id": str(suggestion.id), "suggested_content": suggestion.suggested_content, "status": "pending"}


class DecideSuggestionRequest(BaseModel):
    decision: str


@router.post("/projects/{project_id}/speckit/draft-suggestions/{suggestion_id}/decide")
def decide_suggestion_route(
    project_id: uuid.UUID,
    suggestion_id: uuid.UUID,
    body: DecideSuggestionRequest,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> SuggestionResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.SPECKIT_CONTEXT_MANAGE)

    try:
        suggestion = decide_draft_suggestion(db, project_id, suggestion_id, accept=body.decision == "accept")
    except (SuggestionNotFound, ContextNotFound):
        raise _not_found() from None
    except ContextAlreadySubmitted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "context_already_submitted"}}
        ) from None
    return _suggestion_response(suggestion)


@router.post("/projects/{project_id}/speckit/contexts/{context_id}/export")
def request_export_route(
    project_id: uuid.UUID,
    context_id: uuid.UUID,
    response: Response,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
) -> dict:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.SPECKIT_EXPORT_REQUEST)

    try:
        context, export = request_export(db, session.user_id, project_id, context_id, settings)
    except ContextNotFound:
        raise _not_found() from None
    except ContextAlreadySubmitted:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "context_already_submitted"}}
        ) from None

    if export is not None:
        response.status_code = status.HTTP_201_CREATED
        return {
            "id": str(export.id),
            "version_label": export.version_label,
            "approval_request_id": str(export.approval_request_id) if export.approval_request_id else None,
        }
    response.status_code = status.HTTP_202_ACCEPTED
    return {"approval_request_id": str(context.approval_request_id), "status": "pending_approval"}


class ExportSummaryResponse(BaseModel):
    id: uuid.UUID
    version_label: str
    created_at: datetime
    approval_request_id: uuid.UUID | None


class ExportDetailResponse(ExportSummaryResponse):
    context_id: uuid.UUID
    export_content: str


def _export_summary(export: SpecKitExport) -> ExportSummaryResponse:
    return ExportSummaryResponse(
        id=export.id, version_label=export.version_label, created_at=export.created_at,
        approval_request_id=export.approval_request_id,
    )


@router.get("/projects/{project_id}/speckit/exports")
def list_exports_route(
    project_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> list[ExportSummaryResponse]:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.SPECKIT_CONTEXT_MANAGE)

    exports = get_export_history(db, project_id)
    return [_export_summary(e) for e in exports]


@router.get("/projects/{project_id}/speckit/exports/{export_id}")
def get_export_route(
    project_id: uuid.UUID,
    export_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> ExportDetailResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.SPECKIT_CONTEXT_MANAGE)

    repo = SpecKitRepository(db)
    export = repo.get_export_by_id(export_id)
    if export is None or export.project_id != project_id:
        raise _not_found()
    return ExportDetailResponse(
        id=export.id, version_label=export.version_label, created_at=export.created_at,
        approval_request_id=export.approval_request_id, context_id=export.context_id,
        export_content=export.export_content,
    )
