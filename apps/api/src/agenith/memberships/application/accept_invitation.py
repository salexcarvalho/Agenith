"""Accept project invitation (feature 004, US4, T047)."""
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.orm import Session as DbSession

from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import (
    AuthorizationAuditEventType,
    InvitationState,
    OrganizationRole,
    ProjectRole,
    WorkspaceRole,
)
from agenith.memberships.domain.errors import (
    InvitationExpired,
    InvitationNotApproved,
    NotFound,
)
from agenith.memberships.domain.invitation_state_machine import validate_transition
from agenith.memberships.infrastructure.repository import MembershipRepository
from agenith.projects.infrastructure.repository import ProjectRepository
from agenith.workspaces.infrastructure.repository import WorkspaceRepository


@dataclass(frozen=True)
class AcceptInvitationResult:
    project_id: uuid.UUID
    role: ProjectRole
    workspace_membership_created: bool
    organization_membership_created: bool


def accept_invitation(
    db: DbSession,
    actor_user_id: uuid.UUID,
    invitation_id: uuid.UUID,
) -> AcceptInvitationResult:
    """Accept an approved Project invitation.

    Acceptance is the invitee's consent, and it provisions the whole membership path in one
    transaction (FR-011): the minimum OrganizationMembership (role MEMBER) and
    WorkspaceMembership (role VIEWER) where the invitee had none, plus the ProjectMembership
    with the approved role.

    Provisioning the Organization row here is what makes the flow reachable at all. Proposing
    an invitation never required the invitee to already belong to the Organization — the whole
    point is inviting someone from outside — yet acceptance used to demand a pre-existing
    OrganizationMembership, and nothing in the system creates one except founding an
    Organization. The result was that every invitation could be proposed and approved and then
    always failed at `accept` with `membership_path_invalid`, so no Organization could ever
    gain a second member. Consent is preserved: nobody is enrolled in any scope without
    accepting, and the owner keeps `cancel` before acceptance and `revoke` after it.

    Args:
        db: Database session
        actor_user_id: The authenticated caller — must be the invitation's invitee.
        invitation_id: Invitation to accept

    Raises:
        NotFound: If the invitation, its Project, or its Workspace does not exist.
        InvitationNotApproved: If caller is not the invitee, or invitation is not `approved`.
        InvitationExpired: If the invitation is past `expires_at`.
    """
    membership_repo = MembershipRepository(db)

    invitation = membership_repo.get_project_invitation_by_id(invitation_id)
    if invitation is None:
        raise NotFound("Invitation not found")

    if invitation.state != InvitationState.APPROVED:
        raise InvitationNotApproved("Invitation is not approved")

    now = datetime.now(UTC)
    if invitation.expires_at <= now:
        raise InvitationExpired("Invitation has expired")

    project = ProjectRepository(db).get_by_id(invitation.project_id)
    if project is None:
        raise NotFound("Project not found")

    workspace = WorkspaceRepository(db).get_by_id(project.workspace_id)
    if workspace is None:
        raise NotFound("Workspace not found")

    validate_transition(invitation.state, InvitationState.ACCEPTED)

    organization_membership_created = False
    if not membership_repo.has_organization_membership(actor_user_id, workspace.organization_id):
        membership_repo.create_organization_membership(
            id=uuid.uuid4(),
            organization_id=workspace.organization_id,
            user_id=actor_user_id,
            role=OrganizationRole.MEMBER,
            created_at=None,
        )
        organization_membership_created = True

    workspace_membership_created = False
    if not membership_repo.has_workspace_membership(actor_user_id, workspace.id):
        membership_repo.create_workspace_membership(
            id=uuid.uuid4(),
            workspace_id=workspace.id,
            user_id=actor_user_id,
            role=WorkspaceRole.VIEWER,
            created_at=None,
        )
        workspace_membership_created = True

    membership_repo.create_project_membership(
        id=uuid.uuid4(),
        project_id=project.id,
        user_id=actor_user_id,
        role=invitation.suggested_role,
        approver=False,
        created_at=now,
    )

    membership_repo.update_invitation_state(
        invitation_id=invitation_id,
        new_state=InvitationState.ACCEPTED,
        accepted_at=now,
    )

    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.INVITATION_ACCEPTED,
        actor_user_id=actor_user_id,
        subject_user_id=actor_user_id,
        organization_id=workspace.organization_id,
        workspace_id=workspace.id,
        project_id=project.id,
        event_metadata={
            "invitation_id": str(invitation_id),
            "organization_membership_created": organization_membership_created,
            "workspace_membership_created": workspace_membership_created,
        },
    )

    return AcceptInvitationResult(
        project_id=project.id,
        role=invitation.suggested_role,
        workspace_membership_created=workspace_membership_created,
        organization_membership_created=organization_membership_created,
    )
