"""Organizations API routes."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field

from agenith.identity.api.dependencies import get_current_session, get_db
from agenith.identity.domain.entities import Session as SessionEntity
from agenith.memberships.infrastructure.repository import MembershipRepository
from agenith.organizations.application.create_organization import CreateOrganization
from agenith.organizations.application.list_organizations import ListOrganizations
from agenith.organizations.domain.errors import OrganizationNameInvalid
from agenith.organizations.infrastructure.repository import OrganizationRepository
from agenith.workspaces.infrastructure.repository import WorkspaceRepository

router = APIRouter(prefix="/organizations", tags=["organizations"])


class CreateOrganizationRequest(BaseModel):
    """Request to create an organization."""

    name: str = Field(..., min_length=1, max_length=255)


class OrganizationResponse(BaseModel):
    """Organization response."""

    id: UUID
    name: str
    role: str | None = None

    model_config = ConfigDict(from_attributes=True)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_organization(
    body: CreateOrganizationRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> OrganizationResponse:
    """Create a new organization with OWNER membership and default workspace."""
    org_repo = OrganizationRepository(db)
    membership_repo = MembershipRepository(db)
    workspace_repo = WorkspaceRepository(db)

    service = CreateOrganization(org_repo, membership_repo, workspace_repo)

    try:
        org = service.execute(user_id=session.user_id, name=body.name)
        return OrganizationResponse(id=org.id, name=org.name)
    except OrganizationNameInvalid as e:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(e))


@router.get("")
def list_organizations(
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> list[OrganizationResponse]:
    """List organizations accessible to the current user."""
    org_repo = OrganizationRepository(db)

    service = ListOrganizations(org_repo)
    orgs = service.execute(user_id=session.user_id)

    return [OrganizationResponse(id=org.id, name=org.name, role=role) for org, role in orgs]
