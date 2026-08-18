"""Projects API routes."""

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from agenith.identity.api.dependencies import get_current_session, get_db
from agenith.identity.domain.entities import Session as SessionEntity
from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType
from agenith.memberships.infrastructure.repository import MembershipRepository
from agenith.projects.application.archive_project import ArchiveProject
from agenith.projects.application.create_project import CreateProject
from agenith.projects.application.home_aggregation import HomeAggregationService
from agenith.projects.application.list_workspace_projects import ListWorkspaceProjects
from agenith.projects.application.project_switcher import ProjectSwitcher
from agenith.projects.application.restore_project import RestoreProject
from agenith.projects.application.update_project import UpdateProject
from agenith.projects.domain.errors import InvalidVisibility, ProjectNotFound
from agenith.projects.infrastructure.repository import ProjectRepository
from agenith.workspaces.infrastructure.repository import WorkspaceRepository

router = APIRouter(prefix="/projects", tags=["projects"])


class CreateProjectRequest(BaseModel):
    """Request to create a project."""

    workspace_id: UUID
    name: str = Field(..., min_length=1, max_length=255)
    visibility: str = Field(..., pattern="^(PRIVATE|WORKSPACE)$")


class UpdateProjectRequest(BaseModel):
    """Request to update a project."""

    name: str | None = Field(None, min_length=1, max_length=255)
    visibility: str | None = Field(None, pattern="^(PRIVATE|WORKSPACE)$")


class ProjectResponse(BaseModel):
    """Project response."""

    id: UUID
    workspace_id: UUID
    name: str
    visibility: str
    is_member: bool | None = None
    archived_at: datetime | None = None

    class Config:
        from_attributes = True


@router.post("", status_code=status.HTTP_201_CREATED)
def create_project(
    body: CreateProjectRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> ProjectResponse:
    """Create a project in a workspace."""
    # Check workspace membership first
    from agenith.workspaces.infrastructure.models import WorkspaceModel

    workspace = db.query(WorkspaceModel).filter_by(id=body.workspace_id).first()
    if not workspace:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")

    membership_repo = MembershipRepository(db)
    if not membership_repo.has_organization_membership(session.user_id, workspace.organization_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")

    project_repo = ProjectRepository(db)
    workspace_repo = WorkspaceRepository(db)

    service = CreateProject(project_repo, membership_repo, workspace_repo)

    try:
        project = service.execute(
            user_id=session.user_id,
            workspace_id=body.workspace_id,
            name=body.name,
            visibility=body.visibility,
        )
        return ProjectResponse(
            id=project.id,
            workspace_id=project.workspace_id,
            name=project.name,
            visibility=project.visibility.value,
            is_member=True,  # Creator is always a member
        )
    except InvalidVisibility as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))


@router.patch("/{project_id}", status_code=status.HTTP_200_OK)
def update_project(
    project_id: UUID,
    body: UpdateProjectRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> ProjectResponse:
    """Update a project (name and/or visibility)."""
    from agenith.memberships.domain.entities import ProjectRole

    project_repo = ProjectRepository(db)
    existing = project_repo.get_by_id(project_id)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    membership_repo = MembershipRepository(db)
    caller_membership = membership_repo.get_project_membership(session.user_id, project_id)
    if caller_membership is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    if caller_membership.role != ProjectRole.PROJECT_MANAGER:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail={"error": {"code": "forbidden"}})

    service = UpdateProject(project_repo)

    try:
        project = service.execute(
            project_id=project_id,
            name=body.name,
            visibility=body.visibility,
        )
        return ProjectResponse(
            id=project.id,
            workspace_id=project.workspace_id,
            name=project.name,
            visibility=project.visibility.value,
        )
    except ProjectNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")
    except InvalidVisibility as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))


@router.post("/{project_id}/archive", status_code=status.HTTP_200_OK)
def archive_project(
    project_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> ProjectResponse:
    """Archive a project."""
    from agenith.memberships.domain.entities import ProjectRole

    project_repo = ProjectRepository(db)
    existing = project_repo.get_by_id(project_id)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    membership_repo = MembershipRepository(db)
    caller_membership = membership_repo.get_project_membership(session.user_id, project_id)
    if caller_membership is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    if caller_membership.role != ProjectRole.PROJECT_MANAGER:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail={"error": {"code": "forbidden"}})

    service = ArchiveProject(project_repo)

    try:
        project = service.execute(project_id=project_id)
        workspace = WorkspaceRepository(db).get_by_id(project.workspace_id)
        record_audit_event(
            db=db,
            event_type=AuthorizationAuditEventType.PROJECT_ARCHIVED,
            actor_user_id=session.user_id,
            organization_id=workspace.organization_id if workspace else None,
            workspace_id=project.workspace_id,
            project_id=project_id,
            event_metadata={"project_name": project.name},
        )
        return ProjectResponse(
            id=project.id,
            workspace_id=project.workspace_id,
            name=project.name,
            visibility=project.visibility.value,
            archived_at=project.archived_at,
        )
    except ProjectNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")


@router.post("/{project_id}/unarchive", status_code=status.HTTP_200_OK)
def unarchive_project(
    project_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> ProjectResponse:
    """Restore an archived project (feature 027) — same PROJECT_MANAGER gate as archive."""
    from agenith.memberships.domain.entities import ProjectRole

    project_repo = ProjectRepository(db)
    existing = project_repo.get_by_id(project_id)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")

    membership_repo = MembershipRepository(db)
    caller_membership = membership_repo.get_project_membership(session.user_id, project_id)
    if caller_membership is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    if caller_membership.role != ProjectRole.PROJECT_MANAGER:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail={"error": {"code": "forbidden"}})

    service = RestoreProject(project_repo)

    try:
        project = service.execute(project_id=project_id)
        workspace = WorkspaceRepository(db).get_by_id(project.workspace_id)
        record_audit_event(
            db=db,
            event_type=AuthorizationAuditEventType.PROJECT_RESTORED,
            actor_user_id=session.user_id,
            organization_id=workspace.organization_id if workspace else None,
            workspace_id=project.workspace_id,
            project_id=project_id,
            event_metadata={"project_name": project.name},
        )
        return ProjectResponse(
            id=project.id,
            workspace_id=project.workspace_id,
            name=project.name,
            visibility=project.visibility.value,
            archived_at=project.archived_at,
        )
    except ProjectNotFound:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Project not found")


@router.get("/workspaces/{workspace_id}/projects")
def list_workspace_projects(
    workspace_id: UUID,
    include_archived: bool = False,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> list[ProjectResponse]:
    """List projects in a workspace accessible to the caller."""
    from agenith.workspaces.infrastructure.models import WorkspaceModel

    workspace = db.query(WorkspaceModel).filter_by(id=workspace_id).first()
    if not workspace:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")

    membership_repo = MembershipRepository(db)
    if not membership_repo.has_organization_membership(session.user_id, workspace.organization_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")

    project_repo = ProjectRepository(db)

    service = ListWorkspaceProjects(project_repo)
    projects = service.execute(
        user_id=session.user_id, workspace_id=workspace_id, include_archived=include_archived
    )

    return [
        ProjectResponse(
            id=p.id,
            workspace_id=workspace_id,
            name=p.name,
            visibility=p.visibility,
            is_member=p.is_member,
            archived_at=p.archived_at,
        )
        for p in projects
    ]


@router.get("/switcher")
def get_project_switcher(
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> list[dict]:
    """Get project switcher for the caller (membership-scoped)."""
    project_repo = ProjectRepository(db)
    service = ProjectSwitcher(project_repo)
    projects = service.execute(user_id=session.user_id)

    return [
        {
            "id": p.id,
            "name": p.name,
            "workspace_id": p.workspace_id,
            "visibility": p.visibility,
        }
        for p in projects
    ]


@router.get("/home")
def get_home(
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> dict:
    """Get home aggregation (project list with zero-projects empty state)."""
    project_repo = ProjectRepository(db)
    service = HomeAggregationService(project_repo)
    result = service.execute(user_id=session.user_id)

    return {
        "has_zero_projects": result.has_zero_projects,
        "projects": [
            {
                "id": p.id,
                "name": p.name,
                "workspace_id": p.workspace_id,
                "visibility": p.visibility,
            }
            for p in result.projects
        ],
    }


# Declared after `/switcher` and `/home` on purpose: a `/{project_id}` route registered
# earlier would swallow those literal paths and reject them as malformed UUIDs.
@router.get("/{project_id}", status_code=status.HTTP_200_OK)
def get_project(
    project_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> ProjectResponse:
    """Read a single project the caller is a member of.

    Membership is what grants content access, not workspace visibility: a WORKSPACE-visible
    project is listing-only for non-members (FR-012), so it answers 404 here exactly like a
    project that does not exist. Non-enumeration (FR-016) means the same 404 covers "no such
    project", "not your tenant" and "listed but not yours" — the response never distinguishes.
    """
    project_repo = ProjectRepository(db)
    membership_repo = MembershipRepository(db)

    project = project_repo.get_by_id(project_id)
    if project is None or membership_repo.get_project_membership(session.user_id, project_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail={"error": {"code": "project_not_found"}}
        )

    return ProjectResponse(
        id=project.id,
        workspace_id=project.workspace_id,
        name=project.name,
        visibility=project.visibility.value,
        is_member=True,
        archived_at=project.archived_at,
    )
