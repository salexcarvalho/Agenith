"""Accept project invitation (feature 004, US4, T047)."""
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy.orm import Session as DbSession

from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import (
    AuthorizationAuditEventType,
    InvitationState,
    ProjectRole,
    WorkspaceRole,
)
from agenith.memberships.domain.errors import (
    InvitationExpired,
    InvitationNotApproved,
    MembershipPathInvalid,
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


def accept_invitation(
    db: DbSession,
    actor_user_id: uuid.UUID,
    invitation_id: uuid.UUID,
) -> AcceptInvitationResult:
    """Accept an approved Project invitation.

    Atomically creates the minimum WorkspaceMembership (role VIEWER) if the
    invitee had none for that Workspace, plus the ProjectMembership with the
    approved role, in one transaction (FR-011). Re-verifies the invitee's
    Organization membership still holds at acceptance time (FR-013).

    Args:
        db: Database session
        actor_user_id: The authenticated caller — must be the invitation's invitee.
        invitation_id: Invitation to accept

    Raises:
        NotFound: If the invitation does not exist.
        InvitationNotApproved: If caller is not the invitee, or invitation is not `approved`.
        InvitationExpired: If the invitation is past `expires_at`.
        MembershipPathInvalid: If the invitee's Organization membership no longer holds.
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

    # FR-013: re-verify Organization membership still holds at acceptance time,
    # since it may have been revoked between invitation approval and acceptance.
    if not membership_repo.has_organization_membership(actor_user_id, workspace.organization_id):
        raise MembershipPathInvalid("Invitee's Organization membership no longer holds")

    validate_transition(invitation.state, InvitationState.ACCEPTED)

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
        event_metadata={"invitation_id": str(invitation_id)},
    )

    return AcceptInvitationResult(
        project_id=project.id,
        role=invitation.suggested_role,
        workspace_membership_created=workspace_membership_created,
    )
