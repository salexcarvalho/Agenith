"""Workspaces API routes."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from agenith.identity.api.dependencies import get_current_session, get_db
from agenith.identity.domain.entities import Session as SessionEntity
from agenith.memberships.infrastructure.repository import MembershipRepository
from agenith.workspaces.application.archive_workspace import ArchiveWorkspace
from agenith.workspaces.application.create_workspace import CreateWorkspace
from agenith.workspaces.application.list_workspaces import ListWorkspaces
from agenith.workspaces.application.update_workspace import UpdateWorkspace
from agenith.workspaces.domain.errors import WorkspaceHasActiveProjects, WorkspaceNotFound
from agenith.workspaces.infrastructure.repository import WorkspaceRepository

router = APIRouter(prefix="/workspaces", tags=["workspaces"])


class CreateWorkspaceRequest(BaseModel):
    """Request to create a workspace."""

    organization_id: UUID
    name: str = Field(..., min_length=1, max_length=255)


class UpdateWorkspaceRequest(BaseModel):
    """Request to update a workspace."""

    name: str = Field(..., min_length=1, max_length=255)


class WorkspaceResponse(BaseModel):
    """Workspace response."""

    id: UUID
    organization_id: UUID
    name: str
    is_default: bool
    archived_at: object | None = None

    class Config:
        from_attributes = True


@router.get("/{workspace_id}", status_code=status.HTTP_200_OK)
def get_workspace(
    workspace_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> WorkspaceResponse:
    """Resolve a workspace and its organization for an authenticated member."""
    workspace = WorkspaceRepository(db).get_by_id(workspace_id)
    if not workspace or not MembershipRepository(db).has_organization_membership(
        session.user_id, workspace.organization_id
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    return WorkspaceResponse(
        id=workspace.id,
        organization_id=workspace.organization_id,
        name=workspace.name,
        is_default=workspace.is_default,
        archived_at=workspace.archived_at,
    )


@router.post("", status_code=status.HTTP_201_CREATED)
def create_workspace(
    body: CreateWorkspaceRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> WorkspaceResponse:
    """Create a workspace in an organization."""
    membership_repo = MembershipRepository(db)

    # Check organization membership
    if not membership_repo.has_organization_membership(session.user_id, body.organization_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")

    workspace_repo = WorkspaceRepository(db)
    service = CreateWorkspace(workspace_repo)

    workspace = service.execute(
        organization_id=body.organization_id,
        user_id=session.user_id,
        name=body.name,
    )

    return WorkspaceResponse(
        id=workspace.id,
        organization_id=workspace.organization_id,
        name=workspace.name,
        is_default=workspace.is_default,
        archived_at=workspace.archived_at,
    )


@router.patch("/{workspace_id}", status_code=status.HTTP_200_OK)
def update_workspace(
    workspace_id: UUID,
    body: UpdateWorkspaceRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> WorkspaceResponse:
    """Update a workspace (rename)."""
    workspace_repo = WorkspaceRepository(db)
    existing = workspace_repo.get_by_id(workspace_id)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")

    membership_repo = MembershipRepository(db)
    if not membership_repo.has_organization_membership(
        session.user_id, existing.organization_id
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")

    service = UpdateWorkspace(workspace_repo)

    try:
        workspace = service.execute(workspace_id=workspace_id, name=body.name)
        return WorkspaceResponse(
            id=workspace.id,
            organization_id=workspace.organization_id,
            name=workspace.name,
            is_default=workspace.is_default,
            archived_at=workspace.archived_at,
        )
    except WorkspaceNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")


@router.post("/{workspace_id}/archive", status_code=status.HTTP_200_OK)
def archive_workspace(
    workspace_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> WorkspaceResponse:
    """Archive a workspace."""
    workspace_repo = WorkspaceRepository(db)
    existing = workspace_repo.get_by_id(workspace_id)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")

    membership_repo = MembershipRepository(db)
    if not membership_repo.has_organization_membership(
        session.user_id, existing.organization_id
    ):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")

    service = ArchiveWorkspace(workspace_repo)

    try:
        workspace = service.execute(workspace_id=workspace_id)
        return WorkspaceResponse(
            id=workspace.id,
            organization_id=workspace.organization_id,
            name=workspace.name,
            is_default=workspace.is_default,
            archived_at=workspace.archived_at,
        )
    except WorkspaceNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")
    except WorkspaceHasActiveProjects as e:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": {"code": "workspace_has_active_projects", "active_project_count": e.active_project_count}},
        )


@router.get("")
def list_workspaces(
    organization_id: UUID,
    include_archived: bool = False,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> list[WorkspaceResponse]:
    """List workspaces in an organization."""
    membership_repo = MembershipRepository(db)

    # Check organization membership
    if not membership_repo.has_organization_membership(session.user_id, organization_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")

    workspace_repo = WorkspaceRepository(db)
    service = ListWorkspaces(workspace_repo)

    workspaces = service.execute(
        organization_id=organization_id,
        include_archived=include_archived,
    )

    return [
        WorkspaceResponse(
            id=ws.id,
            organization_id=ws.organization_id,
            name=ws.name,
            is_default=ws.is_default,
            archived_at=ws.archived_at,
        )
        for ws in workspaces
    ]
