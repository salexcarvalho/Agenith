"""GitHub Integration API routes (feature 016).

Paths reflect the actual `main.py` router-registration convention (no `/api/` prefix — same
correction made by every contract from 009 onward vs. its originally-drafted paths).

404 (non-enumerating) when the caller has no Organization/Project access at all (FR-016); 403 when
access is established but the specific `integrations:github:*` capability is missing (mirrors
006-015's established authorization-error precedent).
"""
from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Response, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session as DbSession

from agenith.config import Settings
from agenith.identity.api.dependencies import get_current_session, get_db, get_settings_dep
from agenith.identity.domain.entities import Session as SessionEntity
from agenith.integrations.github.application.connect_account import (
    connect_account,
    revoke_account,
    set_webhook_secret,
)
from agenith.integrations.github.application.create_issue import (
    finalize_issue_creation,
    request_issue_creation,
)
from agenith.integrations.github.application.create_issue_batch import (
    BatchTooLarge,
    EmptySelection,
    create_issue_batch,
)
from agenith.integrations.github.application.get_issue_status import get_issue_status
from agenith.integrations.github.application.link_repository import link_repository
from agenith.integrations.github.application.request_issue_draft import request_issue_draft
from agenith.integrations.github.domain.entities import (
    GithubConnection,
    GithubRepositoryLink,
    TaskGithubRef,
)
from agenith.integrations.github.domain.errors import (
    DuplicateIssueLink,
    GithubCallFailed,
    NoActiveConnection,
    NoRepositoryLinked,
)
from agenith.integrations.github.infrastructure.repository import GithubRepository
from agenith.memberships.domain.capability_matrix import Capability, has_capability
from agenith.memberships.domain.entities import OrganizationRole
from agenith.memberships.infrastructure.repository import MembershipRepository
from agenith.projects.infrastructure.repository import ProjectRepository
from agenith.tasks.domain.errors import TaskNotFound
from agenith.tasks.infrastructure.repository import TaskRepository
from agenith.workspaces.infrastructure.repository import WorkspaceRepository

router = APIRouter(tags=["integrations-github"])


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": {"code": "not_found"}})


def _forbidden(code: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail={"error": {"code": code}})


def _require_org_owner(membership_repo: MembershipRepository, user_id: uuid.UUID, organization_id: uuid.UUID):
    membership = membership_repo.get_organization_membership(user_id, organization_id)
    if membership is None:
        raise _not_found()
    if membership.role != OrganizationRole.OWNER:
        raise _forbidden("integrations_github_connect_forbidden")
    return membership


def _require_project_capability(
    membership_repo: MembershipRepository, user_id: uuid.UUID, project_id: uuid.UUID, capability: Capability
):
    membership = membership_repo.get_project_membership(user_id, project_id)
    if membership is None:
        raise _not_found()
    if not has_capability("project", membership.role, capability):
        raise _forbidden(f"{capability.value.replace(':', '_')}_forbidden")
    return membership


def _resolve_task_project(db: DbSession, task_id: uuid.UUID) -> uuid.UUID:
    task = TaskRepository(db).get_task_by_id(task_id)
    if task is None:
        raise _not_found()
    return task.project_id


class ConnectRequest(BaseModel):
    access_token: str


class ConnectionResponse(BaseModel):
    id: uuid.UUID
    masked_display: str
    github_account_login: str
    connected_by: uuid.UUID
    created_at: datetime


def _connection_response(connection: GithubConnection) -> ConnectionResponse:
    return ConnectionResponse(
        id=connection.id, masked_display=connection.masked_display,
        github_account_login=connection.github_account_login, connected_by=connection.connected_by,
        created_at=connection.created_at,
    )


@router.post("/organizations/{org_id}/integrations/github/connection", status_code=status.HTTP_201_CREATED)
def connect_route(
    org_id: uuid.UUID,
    body: ConnectRequest,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
) -> ConnectionResponse:
    membership_repo = MembershipRepository(db)
    _require_org_owner(membership_repo, session.user_id, org_id)

    try:
        connection = connect_account(db, settings.AI_CREDENTIAL_ENCRYPTION_KEY, session.user_id, org_id, body.access_token)
    except GithubCallFailed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "invalid_credential"}}
        ) from None
    return _connection_response(connection)


class WebhookSecretRequest(BaseModel):
    secret: str = Field(min_length=16, max_length=200)


@router.put(
    "/organizations/{org_id}/integrations/github/webhook-secret",
    status_code=status.HTTP_204_NO_CONTENT,
)
def set_webhook_secret_route(
    org_id: uuid.UUID,
    body: WebhookSecretRequest,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
) -> None:
    membership_repo = MembershipRepository(db)
    _require_org_owner(membership_repo, session.user_id, org_id)
    try:
        set_webhook_secret(db, settings.AI_CREDENTIAL_ENCRYPTION_KEY, session.user_id, org_id, body.secret)
    except NoActiveConnection:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": {"code": "no_active_connection"}},
        ) from None


@router.get("/organizations/{org_id}/integrations/github/connection")
def get_connection_route(
    org_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> ConnectionResponse:
    _require_org_owner(MembershipRepository(db), session.user_id, org_id)
    connection = GithubRepository(db).get_active_connection(org_id)
    if connection is None:
        raise _not_found()
    return _connection_response(connection)


@router.delete("/organizations/{org_id}/integrations/github/connection", status_code=status.HTTP_204_NO_CONTENT)
def revoke_connection_route(
    org_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> None:
    membership_repo = MembershipRepository(db)
    _require_org_owner(membership_repo, session.user_id, org_id)
    revoke_account(db, session.user_id, org_id)


class LinkRepositoryRequest(BaseModel):
    repository_owner: str
    repository_name: str


class RepositoryLinkResponse(BaseModel):
    id: uuid.UUID
    repository_owner: str
    repository_name: str
    linked_by: uuid.UUID
    created_at: datetime


def _link_response(link: GithubRepositoryLink) -> RepositoryLinkResponse:
    return RepositoryLinkResponse(
        id=link.id, repository_owner=link.repository_owner, repository_name=link.repository_name,
        linked_by=link.linked_by, created_at=link.created_at,
    )


@router.post("/projects/{project_id}/integrations/github/repositories", status_code=status.HTTP_201_CREATED)
def link_repository_route(
    project_id: uuid.UUID,
    body: LinkRepositoryRequest,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> RepositoryLinkResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.INTEGRATIONS_GITHUB_LINK)

    project = ProjectRepository(db).get_by_id(project_id)
    assert project is not None
    workspace = WorkspaceRepository(db).get_by_id(project.workspace_id)
    assert workspace is not None

    try:
        link = link_repository(
            db, session.user_id, workspace.organization_id, project_id, body.repository_owner, body.repository_name
        )
    except NoActiveConnection:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "no_active_connection"}}
        ) from None
    return _link_response(link)


@router.get("/projects/{project_id}/integrations/github/repositories")
def list_repository_links_route(
    project_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> list[RepositoryLinkResponse]:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.INTEGRATIONS_GITHUB_LINK)

    repo = GithubRepository(db)
    return [_link_response(link) for link in repo.list_repository_links(project_id)]


class DraftRequest(BaseModel):
    instruction: str | None = None
    title: str | None = None
    body: str | None = None


@router.post("/tasks/{task_id}/integrations/github/draft", status_code=status.HTTP_201_CREATED)
def draft_issue_route(
    task_id: uuid.UUID,
    body: DraftRequest,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
) -> dict:
    project_id = _resolve_task_project(db, task_id)
    membership_repo = MembershipRepository(db)
    _require_project_capability(
        membership_repo, session.user_id, project_id, Capability.INTEGRATIONS_GITHUB_CREATE_ISSUE
    )

    repo = GithubRepository(db)
    if not repo.list_repository_links(project_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "no_repository_linked"}}
        )

    if body.title is not None:
        return {"task_id": str(task_id), "title": body.title, "body": body.body or "", "status": "draft"}

    drafted = request_issue_draft(
        db, settings.AI_CREDENTIAL_ENCRYPTION_KEY, session.user_id, project_id, body.instruction or ""
    )
    if drafted is None:
        return {"task_id": str(task_id), "status": "unavailable"}
    return {"task_id": str(task_id), "title": drafted[:80], "body": drafted, "status": "draft"}


class CreateIssueRequest(BaseModel):
    title: str
    body: str = ""


def _ref_response(ref: TaskGithubRef) -> dict:
    return {
        "external_id": ref.external_id, "external_url": ref.external_url,
        "status": ref.status.value if ref.status else None,
        "repository_link_id": str(ref.repository_link_id) if ref.repository_link_id else None,
    }


@router.post("/tasks/{task_id}/integrations/github/issue")
def create_issue_route(
    task_id: uuid.UUID,
    body: CreateIssueRequest,
    response: Response,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
) -> dict:
    project_id = _resolve_task_project(db, task_id)
    membership_repo = MembershipRepository(db)
    _require_project_capability(
        membership_repo, session.user_id, project_id, Capability.INTEGRATIONS_GITHUB_CREATE_ISSUE
    )

    try:
        ref, request_id = request_issue_creation(
            db, settings.AI_CREDENTIAL_ENCRYPTION_KEY, session.user_id, task_id, body.title, body.body, settings
        )
    except DuplicateIssueLink:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "duplicate_issue_link"}}
        ) from None
    except NoRepositoryLinked:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "no_repository_linked"}}
        ) from None
    except GithubCallFailed:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail={"error": {"code": "github_call_failed"}}
        ) from None

    if ref is not None:
        response.status_code = status.HTTP_201_CREATED
        return _ref_response(ref)
    response.status_code = status.HTTP_202_ACCEPTED
    return {"approval_request_id": str(request_id), "status": "pending_approval"}


class SyncSettingsRequest(BaseModel):
    auto_move_on_issue_close: bool
    target_column_id: uuid.UUID | None = None


class SyncSettingsResponse(BaseModel):
    auto_move_on_issue_close: bool
    target_column_id: uuid.UUID | None


@router.get("/projects/{project_id}/github/sync-settings")
def get_sync_settings_route(
    project_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> SyncSettingsResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(
        membership_repo, session.user_id, project_id, Capability.INTEGRATIONS_GITHUB_LINK
    )
    from agenith.integrations.github.application.sync_settings import get_sync_settings

    current = get_sync_settings(db, project_id)
    return SyncSettingsResponse(
        auto_move_on_issue_close=current.auto_move_on_issue_close,
        target_column_id=current.target_column_id,
    )


@router.put("/projects/{project_id}/github/sync-settings")
def put_sync_settings_route(
    project_id: uuid.UUID,
    body: SyncSettingsRequest,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> SyncSettingsResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(
        membership_repo, session.user_id, project_id, Capability.INTEGRATIONS_GITHUB_LINK
    )
    from agenith.integrations.github.application.sync_settings import (
        InvalidTargetColumn,
        update_sync_settings,
    )

    try:
        updated = update_sync_settings(
            db, session.user_id, project_id, body.auto_move_on_issue_close, body.target_column_id
        )
    except InvalidTargetColumn:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"error": {"code": "invalid_target_column"}},
        ) from None
    return SyncSettingsResponse(
        auto_move_on_issue_close=updated.auto_move_on_issue_close,
        target_column_id=updated.target_column_id,
    )


def _find_pending_issue_request_id(db: DbSession, project_id: uuid.UUID, task_id: uuid.UUID) -> uuid.UUID | None:
    """No row exists yet for a pending creation (research.md Decision 3), so the only place a
    pending request is discoverable from is 013's own ApprovalRequest.action_context — scanned
    here rather than adding a github-specific pending-state table (mirrors 015's poll pattern)."""
    from agenith.approvals.infrastructure.repository import ApprovalRepository

    for request in ApprovalRepository(db).list_requests_for_project(project_id):
        if (
            request.action_context.get("kind") == "github_issue_create"
            and request.action_context.get("task_id") == str(task_id)
        ):
            return request.id
    return None


@router.get("/tasks/{task_id}/integrations/github/mirror")
def get_mirror_route(
    task_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> dict:
    """Feature 033 — mirrored external state for a linked task (view capability suffices)."""
    from sqlalchemy import select

    from agenith.integrations.github.infrastructure.models import GithubRefItemModel
    from agenith.tasks.infrastructure.models import TaskGithubRefModel

    project_id = _resolve_task_project(db, task_id)
    membership_repo = MembershipRepository(db)
    _require_project_capability(
        membership_repo, session.user_id, project_id, Capability.INTEGRATIONS_GITHUB_CREATE_ISSUE
    )

    from agenith.integrations.github.application.process_webhook import recompute_divergence
    from agenith.integrations.github.application.sync_settings import (
        finalize_auto_move_if_approved,
    )

    finalize_auto_move_if_approved(db, project_id, task_id)
    recompute_divergence(db, task_id)

    refs = list(
        db.execute(
            select(TaskGithubRefModel).where(
                TaskGithubRefModel.task_id == task_id,
                TaskGithubRefModel.external_id.is_not(None),
            )
        ).scalars()
    )
    if not refs:
        raise _not_found()
    payload = []
    for ref in refs:
        items = list(
            db.execute(
                select(GithubRefItemModel)
                .where(GithubRefItemModel.ref_id == ref.id)
                .order_by(GithubRefItemModel.created_at)
            ).scalars()
        )
        payload.append(
            {
                "external_id": ref.external_id,
                "external_url": ref.external_url,
                "issue_state": ref.issue_state,
                "issue_state_updated_at": ref.issue_state_updated_at.isoformat()
                if ref.issue_state_updated_at
                else None,
                "diverged": ref.diverged,
                "items": [
                    {
                        "kind": item.kind,
                        "identifier": item.identifier,
                        "url": item.url,
                        "state": item.state,
                    }
                    for item in items
                ],
            }
        )
    return {"refs": payload}


@router.get("/tasks/{task_id}/integrations/github/issue")
def get_issue_route(
    task_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
) -> dict:
    project_id = _resolve_task_project(db, task_id)
    membership_repo = MembershipRepository(db)
    _require_project_capability(
        membership_repo, session.user_id, project_id, Capability.INTEGRATIONS_GITHUB_CREATE_ISSUE
    )

    ref = get_issue_status(db, task_id)
    if ref is None:
        pending_request_id = _find_pending_issue_request_id(db, project_id, task_id)
        if pending_request_id is not None:
            ref = finalize_issue_creation(db, settings.AI_CREDENTIAL_ENCRYPTION_KEY, pending_request_id)
    if ref is None:
        raise _not_found()
    return _ref_response(ref)


# --- Batch issue creation (feature 032) ---


class IssueBatchRequest(BaseModel):
    task_ids: list[uuid.UUID] = Field(..., min_length=1, max_length=30)


class IssueBatchOutcomeResponse(BaseModel):
    task_id: uuid.UUID
    status: str
    issue_url: str | None
    error: str | None


class IssueBatchResponse(BaseModel):
    outcomes: list[IssueBatchOutcomeResponse]


@router.post("/projects/{project_id}/github/issue-batches")
def create_issue_batch_route(
    project_id: uuid.UUID,
    body: IssueBatchRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
    settings=Depends(get_settings_dep),
):
    membership_repo = MembershipRepository(db)
    _require_project_capability(
        membership_repo, session.user_id, project_id, Capability.INTEGRATIONS_GITHUB_CREATE_ISSUE
    )
    try:
        result = create_issue_batch(
            db, settings.AI_CREDENTIAL_ENCRYPTION_KEY, session.user_id, project_id,
            body.task_ids, settings,
        )
    except EmptySelection:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "empty_selection"}}
        ) from None
    except BatchTooLarge:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "batch_too_large"}}
        ) from None
    except TaskNotFound:
        raise _not_found() from None
    except DuplicateIssueLink:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "task_already_linked"}}
        ) from None
    except NoRepositoryLinked:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail={"error": {"code": "no_repository_linked"}}
        ) from None

    if result.blocked_approval_request_id is not None:
        return JSONResponse(
            status_code=status.HTTP_202_ACCEPTED,
            content={"approval_request_id": str(result.blocked_approval_request_id)},
        )
    return IssueBatchResponse(
        outcomes=[
            IssueBatchOutcomeResponse(
                task_id=o.task_id, status=o.status, issue_url=o.issue_url, error=o.error
            )
            for o in result.outcomes
        ]
    )
