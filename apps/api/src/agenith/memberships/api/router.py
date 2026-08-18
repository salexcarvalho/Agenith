"""Membership, role-assignment and invitation lifecycle API routes (feature 004)."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel

from agenith.config import Settings
from agenith.identity.api.dependencies import (
    get_audit_writer,
    get_current_session,
    get_db,
    get_session_repository,
    get_settings_dep,
    get_user_repository,
)
from agenith.identity.application.deactivate_account import deactivate_account
from agenith.identity.application.reactivate_account import reactivate_account
from agenith.identity.domain.entities import Session as SessionEntity
from agenith.identity.domain.errors import LastActiveOwnerError
from agenith.identity.infrastructure.audit import AuditWriter
from agenith.identity.infrastructure.repository import SessionRepository, UserRepository
from agenith.memberships.application.accept_invitation import accept_invitation
from agenith.memberships.application.approve_invitation import approve_invitation
from agenith.memberships.application.cancel_invitation import cancel_invitation
from agenith.memberships.application.list_my_invitations import list_my_invitations
from agenith.memberships.application.lookup_invitee_by_email import lookup_invitee_by_email
from agenith.memberships.application.propose_invitation import propose_invitation
from agenith.memberships.application.reject_invitation import reject_invitation
from agenith.memberships.application.revoke_membership import revoke_membership
from agenith.memberships.application.transfer_ownership import transfer_ownership
from agenith.memberships.domain.capability_matrix import Capability, has_capability
from agenith.memberships.domain.entities import (
    OrganizationRole,
    ProjectRole,
    WorkspaceRole,
)
from agenith.memberships.domain.errors import (
    AlreadyMember,
    InvitationAlreadyPending,
    InvitationExpired,
    InvitationNotApproved,
    InvitationNotPending,
    LastOwnerRequired,
    NotFound,
    NotOrganizationOwner,
    SelfTransferError,
    TransferTargetNotMember,
)
from agenith.memberships.infrastructure.repository import MembershipRepository
from agenith.organizations.application.assign_organization_role import assign_organization_role
from agenith.organizations.infrastructure.repository import OrganizationRepository
from agenith.projects.application.assign_project_role import assign_project_role
from agenith.workspaces.application.assign_workspace_role import assign_workspace_role
from agenith.workspaces.infrastructure.repository import WorkspaceRepository

router = APIRouter(tags=["memberships"])


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": {"code": "not_found"}})


def _forbidden(code: str = "forbidden") -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail={"error": {"code": code}})


# ---------------------------------------------------------------------------
# Organization member role assignment (T027)
# ---------------------------------------------------------------------------


class AssignOrganizationRoleRequest(BaseModel):
    role: OrganizationRole


class OrganizationMembershipResponse(BaseModel):
    organization_id: UUID
    user_id: UUID
    role: OrganizationRole


class OrganizationMemberListItem(BaseModel):
    user_id: UUID
    email: str
    role: OrganizationRole
    lifecycle_state: str
    lifecycle_changed_at: datetime | None = None


class OrganizationMemberListResponse(BaseModel):
    members: list[OrganizationMemberListItem]


@router.get("/organizations/{organization_id}/members")
def list_organization_members_route(
    organization_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> OrganizationMemberListResponse:
    membership_repo = MembershipRepository(db)
    caller = membership_repo.get_organization_membership(session.user_id, organization_id)
    if caller is None:
        raise _not_found()
    if not has_capability("organization", caller.role, Capability.ASSIGN_ORG_ROLE):
        raise _forbidden("organization_members_manage_forbidden")
    user_repo = UserRepository(db)
    items = []
    for membership in membership_repo.list_organization_members(organization_id):
        user = user_repo.get_by_id(membership.user_id)
        assert user is not None
        items.append(
            OrganizationMemberListItem(
                user_id=user.id,
                email=user.email,
                role=membership.role,
                lifecycle_state=user.lifecycle_state.value
                if hasattr(user.lifecycle_state, "value")
                else user.lifecycle_state,
                lifecycle_changed_at=user.lifecycle_changed_at,
            )
        )
    return OrganizationMemberListResponse(members=items)


@router.patch("/organizations/{organization_id}/members/{user_id}")
def assign_organization_role_route(
    organization_id: UUID,
    user_id: UUID,
    body: AssignOrganizationRoleRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> OrganizationMembershipResponse:
    membership_repo = MembershipRepository(db)

    caller_membership = membership_repo.get_organization_membership(
        session.user_id, organization_id
    )
    if caller_membership is None:
        raise _not_found()

    if not has_capability("organization", caller_membership.role, Capability.ASSIGN_ORG_ROLE):
        raise _forbidden()

    target_membership = membership_repo.get_organization_membership(user_id, organization_id)
    if target_membership is None:
        raise _not_found()

    try:
        assign_organization_role(
            db=db,
            actor_user_id=session.user_id,
            target_user_id=user_id,
            organization_id=organization_id,
            new_role=body.role,
        )
    except LastOwnerRequired:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": {"code": "last_owner_required", "message": "Cannot remove or demote the last OWNER"}},
        ) from None

    return OrganizationMembershipResponse(organization_id=organization_id, user_id=user_id, role=body.role)


# ---------------------------------------------------------------------------
# Account lifecycle: administrative deactivate/reactivate, ownership transfer (feature 025)
# ---------------------------------------------------------------------------


def _last_active_owner_conflict(exc: LastActiveOwnerError) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail={
            "error": {
                "code": "last_active_owner",
                "organization_ids": [str(org_id) for org_id in exc.organization_ids],
            }
        },
    )


@router.post("/organizations/{organization_id}/members/{user_id}/deactivate", status_code=204)
def administrative_deactivate_route(
    organization_id: UUID,
    user_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
    users: UserRepository = Depends(get_user_repository),
    sessions: SessionRepository = Depends(get_session_repository),
    audit: AuditWriter = Depends(get_audit_writer),
) -> None:
    membership_repo = MembershipRepository(db)
    caller_membership = membership_repo.get_organization_membership(session.user_id, organization_id)
    if caller_membership is None:
        raise _not_found()
    if not has_capability("organization", caller_membership.role, Capability.ASSIGN_ORG_ROLE):
        raise _forbidden()

    target_membership = membership_repo.get_organization_membership(user_id, organization_id)
    if target_membership is None:
        raise _not_found()

    try:
        deactivate_account(db, users, sessions, audit, session.user_id, user_id)
    except LastActiveOwnerError as exc:
        raise _last_active_owner_conflict(exc) from exc


@router.post("/organizations/{organization_id}/members/{user_id}/reactivate", status_code=204)
def administrative_reactivate_route(
    organization_id: UUID,
    user_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
    users: UserRepository = Depends(get_user_repository),
    audit: AuditWriter = Depends(get_audit_writer),
) -> None:
    membership_repo = MembershipRepository(db)
    caller_membership = membership_repo.get_organization_membership(session.user_id, organization_id)
    if caller_membership is None:
        raise _not_found()
    if not has_capability("organization", caller_membership.role, Capability.ASSIGN_ORG_ROLE):
        raise _forbidden()

    target_membership = membership_repo.get_organization_membership(user_id, organization_id)
    if target_membership is None:
        raise _not_found()

    target_user = users.get_by_id(user_id)
    if target_user is None:
        raise _not_found()

    reactivate_account(users, audit, target_user, is_administrative=True, actor_id=session.user_id)


class TransferOwnershipRequest(BaseModel):
    to_user_id: UUID


@router.post("/organizations/{organization_id}/ownership-transfer", status_code=204)
def transfer_ownership_route(
    organization_id: UUID,
    body: TransferOwnershipRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> None:
    try:
        transfer_ownership(db, session.user_id, organization_id, body.to_user_id)
    except SelfTransferError:
        raise HTTPException(
            status_code=422, detail={"error": {"code": "self_transfer"}}
        ) from None
    except NotOrganizationOwner:
        raise _forbidden() from None
    except TransferTargetNotMember:
        raise _not_found() from None


# ---------------------------------------------------------------------------
# Workspace member role assignment (T027)
# ---------------------------------------------------------------------------


class AssignWorkspaceRoleRequest(BaseModel):
    role: WorkspaceRole


class WorkspaceMembershipResponse(BaseModel):
    workspace_id: UUID
    user_id: UUID
    role: WorkspaceRole


class WorkspaceMemberListItem(BaseModel):
    user_id: UUID
    email: str
    role: WorkspaceRole


class WorkspaceMemberListResponse(BaseModel):
    members: list[WorkspaceMemberListItem]


@router.get("/workspaces/{workspace_id}/members")
def list_workspace_members_route(
    workspace_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> WorkspaceMemberListResponse:
    workspace = WorkspaceRepository(db).get_by_id(workspace_id)
    if workspace is None:
        raise _not_found()
    membership_repo = MembershipRepository(db)
    if not membership_repo.has_organization_membership(session.user_id, workspace.organization_id):
        raise _not_found()
    user_repo = UserRepository(db)
    members = []
    for membership in membership_repo.list_workspace_members(workspace_id):
        user = user_repo.get_by_id(membership.user_id)
        if user is not None:
            members.append(WorkspaceMemberListItem(user_id=user.id, email=user.email, role=membership.role))
    return WorkspaceMemberListResponse(members=members)


@router.patch("/workspaces/{workspace_id}/members/{user_id}")
def assign_workspace_role_route(
    workspace_id: UUID,
    user_id: UUID,
    body: AssignWorkspaceRoleRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> WorkspaceMembershipResponse:
    workspace_repo = WorkspaceRepository(db)
    workspace = workspace_repo.get_by_id(workspace_id)
    if workspace is None:
        raise _not_found()

    membership_repo = MembershipRepository(db)
    caller_membership = membership_repo.get_organization_membership(
        session.user_id, workspace.organization_id
    )
    if caller_membership is None:
        raise _not_found()

    if not has_capability("organization", caller_membership.role, Capability.ASSIGN_WORKSPACE_ROLE):
        raise _forbidden()

    assign_workspace_role(
        db=db,
        actor_user_id=session.user_id,
        target_user_id=user_id,
        workspace_id=workspace_id,
        new_role=body.role,
    )

    return WorkspaceMembershipResponse(workspace_id=workspace_id, user_id=user_id, role=body.role)


# ---------------------------------------------------------------------------
# Project member role assignment (T027)
# ---------------------------------------------------------------------------


class AssignProjectRoleRequest(BaseModel):
    role: ProjectRole | None = None
    approver: bool | None = None


class ProjectMembershipResponse(BaseModel):
    project_id: UUID
    user_id: UUID
    role: ProjectRole
    approver: bool


@router.patch("/projects/{project_id}/members/{user_id}")
def assign_project_role_route(
    project_id: UUID,
    user_id: UUID,
    body: AssignProjectRoleRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> ProjectMembershipResponse:
    membership_repo = MembershipRepository(db)

    caller_membership = membership_repo.get_project_membership(session.user_id, project_id)
    if caller_membership is None:
        raise _not_found()

    if not has_capability("project", caller_membership.role, Capability.ASSIGN_PROJECT_ROLE):
        raise _forbidden()

    try:
        assign_project_role(
            db=db,
            actor_user_id=session.user_id,
            target_user_id=user_id,
            project_id=project_id,
            new_role=body.role,
            approver=body.approver,
        )
    except NotFound:
        raise _not_found() from None

    updated = membership_repo.get_project_membership(user_id, project_id)
    assert updated is not None
    return ProjectMembershipResponse(
        project_id=project_id, user_id=user_id, role=updated.role, approver=updated.approver
    )


# ---------------------------------------------------------------------------
# Propose invitation (T033)
# ---------------------------------------------------------------------------


class ProposeInvitationRequest(BaseModel):
    invitee_user_id: UUID
    suggested_role: ProjectRole


class InvitationResponse(BaseModel):
    id: UUID
    project_id: UUID
    invitee_user_id: UUID
    suggested_role: ProjectRole
    state: str
    expires_at: datetime


class InviteeLookupResponse(BaseModel):
    user_id: UUID
    email: str


@router.get("/projects/{project_id}/invitations/lookup")
def lookup_invitee_by_email_route(
    project_id: UUID,
    email: str,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> InviteeLookupResponse:
    """Resolve a registered account by email (feature 027) — same authorization gate as
    proposing an invitation by ID; never a general-purpose user directory (spec FR-005)."""
    membership_repo = MembershipRepository(db)

    caller_membership = membership_repo.get_project_membership(session.user_id, project_id)
    if caller_membership is None:
        raise _not_found()

    if not has_capability("project", caller_membership.role, Capability.PROPOSE_INVITATION):
        raise _forbidden()

    user = lookup_invitee_by_email(db, email)
    if user is None:
        raise _not_found()

    return InviteeLookupResponse(user_id=user.id, email=user.email)


@router.post("/projects/{project_id}/invitations", status_code=status.HTTP_201_CREATED)
def propose_invitation_route(
    project_id: UUID,
    body: ProposeInvitationRequest,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
) -> InvitationResponse:
    membership_repo = MembershipRepository(db)

    caller_membership = membership_repo.get_project_membership(session.user_id, project_id)
    if caller_membership is None:
        raise _not_found()

    if not has_capability("project", caller_membership.role, Capability.PROPOSE_INVITATION):
        raise _forbidden()

    try:
        invitation_id = propose_invitation(
            db=db,
            actor_user_id=session.user_id,
            project_id=project_id,
            invitee_user_id=body.invitee_user_id,
            suggested_role=body.suggested_role,
            settings=settings,
        )
    except AlreadyMember:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": {"code": "already_member"}},
        ) from None
    except InvitationAlreadyPending:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": {"code": "invitation_already_pending"}},
        ) from None

    invitation = membership_repo.get_project_invitation_by_id(invitation_id)
    assert invitation is not None
    return InvitationResponse(
        id=invitation.id,
        project_id=invitation.project_id,
        invitee_user_id=invitation.invitee_user_id,
        suggested_role=invitation.suggested_role,
        state=invitation.state.value,
        expires_at=invitation.expires_at,
    )


# ---------------------------------------------------------------------------
# Approve / reject invitation (T040)
# ---------------------------------------------------------------------------


class InvitationDecisionResponse(BaseModel):
    id: UUID
    state: str
    decided_at: datetime | None


def _require_project_manager(
    membership_repo: MembershipRepository, user_id: UUID, project_id: UUID
) -> None:
    caller_membership = membership_repo.get_project_membership(user_id, project_id)
    if caller_membership is None:
        raise _not_found()
    if caller_membership.role != ProjectRole.PROJECT_MANAGER:
        raise _forbidden()


@router.post("/projects/{project_id}/invitations/{invitation_id}/approve")
def approve_invitation_route(
    project_id: UUID,
    invitation_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
) -> InvitationDecisionResponse:
    membership_repo = MembershipRepository(db)
    _require_project_manager(membership_repo, session.user_id, project_id)

    invitation = membership_repo.get_project_invitation_by_id(invitation_id)
    if invitation is None or invitation.project_id != project_id:
        raise _not_found()

    try:
        decided_at = approve_invitation(
            db=db, actor_user_id=session.user_id, invitation_id=invitation_id, settings=settings,
        )
    except InvitationNotPending:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail={"error": {"code": "invitation_not_pending"}},
        ) from None
    except InvitationExpired:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail={"error": {"code": "invitation_expired"}},
        ) from None

    return InvitationDecisionResponse(id=invitation_id, state="approved", decided_at=decided_at)


@router.post("/projects/{project_id}/invitations/{invitation_id}/reject")
def reject_invitation_route(
    project_id: UUID,
    invitation_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> InvitationDecisionResponse:
    membership_repo = MembershipRepository(db)
    _require_project_manager(membership_repo, session.user_id, project_id)

    invitation = membership_repo.get_project_invitation_by_id(invitation_id)
    if invitation is None or invitation.project_id != project_id:
        raise _not_found()

    try:
        decided_at = reject_invitation(
            db=db, actor_user_id=session.user_id, invitation_id=invitation_id,
        )
    except InvitationNotPending:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail={"error": {"code": "invitation_not_pending"}},
        ) from None
    except InvitationExpired:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail={"error": {"code": "invitation_expired"}},
        ) from None

    return InvitationDecisionResponse(id=invitation_id, state="rejected", decided_at=decided_at)


# ---------------------------------------------------------------------------
# Cancel invitation (T056)
# ---------------------------------------------------------------------------


class InvitationCancelResponse(BaseModel):
    id: UUID
    state: str


@router.post("/projects/{project_id}/invitations/{invitation_id}/cancel")
def cancel_invitation_route(
    project_id: UUID,
    invitation_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> InvitationCancelResponse:
    membership_repo = MembershipRepository(db)

    caller_membership = membership_repo.get_project_membership(session.user_id, project_id)
    if caller_membership is None:
        raise _not_found()

    invitation = membership_repo.get_project_invitation_by_id(invitation_id)
    if invitation is None or invitation.project_id != project_id:
        raise _not_found()

    is_inviter = invitation.inviter_user_id == session.user_id
    is_project_manager = caller_membership.role == ProjectRole.PROJECT_MANAGER
    if not (is_inviter or is_project_manager):
        raise _forbidden()

    try:
        cancel_invitation(db=db, actor_user_id=session.user_id, invitation_id=invitation_id)
    except InvitationNotPending:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"error": {"code": "invitation_not_cancelable"}},
        ) from None

    return InvitationCancelResponse(id=invitation_id, state="canceled")


# ---------------------------------------------------------------------------
# Accept invitation (T048)
# ---------------------------------------------------------------------------


class AcceptInvitationResponse(BaseModel):
    project_id: UUID
    role: ProjectRole
    workspace_membership_created: bool
    organization_membership_created: bool


class MyInvitationItem(BaseModel):
    id: UUID
    project_id: UUID
    project_name: str
    suggested_role: ProjectRole
    proposed_at: datetime
    expires_at: datetime


class MyInvitationsResponse(BaseModel):
    invitations: list[MyInvitationItem]


@router.get("/invitations/mine")
def list_my_invitations_route(
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> MyInvitationsResponse:
    """Approved, unexpired invitations addressed to the caller across every Project
    (feature 027) — closes the "no discovery route" gap from the 024 audit."""
    items = list_my_invitations(db, session.user_id)
    return MyInvitationsResponse(
        invitations=[
            MyInvitationItem(
                id=item.invitation.id,
                project_id=item.invitation.project_id,
                project_name=item.project_name,
                suggested_role=item.invitation.suggested_role,
                proposed_at=item.invitation.proposed_at,
                expires_at=item.invitation.expires_at,
            )
            for item in items
        ]
    )


@router.post("/invitations/{invitation_id}/accept")
def accept_invitation_route(
    invitation_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> AcceptInvitationResponse:
    membership_repo = MembershipRepository(db)

    invitation = membership_repo.get_project_invitation_by_id(invitation_id)
    if invitation is None:
        raise _not_found()

    if invitation.invitee_user_id != session.user_id:
        raise _forbidden()

    try:
        result = accept_invitation(db=db, actor_user_id=session.user_id, invitation_id=invitation_id)
    except InvitationNotApproved:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail={"error": {"code": "invitation_not_approved"}},
        ) from None
    except InvitationExpired:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail={"error": {"code": "invitation_expired"}},
        ) from None
    except NotFound:
        raise _not_found() from None

    return AcceptInvitationResponse(
        project_id=result.project_id,
        role=result.role,
        workspace_membership_created=result.workspace_membership_created,
        organization_membership_created=result.organization_membership_created,
    )


# ---------------------------------------------------------------------------
# Revoke project member (T056)
# ---------------------------------------------------------------------------


class RevokeMembershipResponse(BaseModel):
    status: str = "revoked"


@router.post("/projects/{project_id}/members/{user_id}/revoke")
def revoke_membership_route(
    project_id: UUID,
    user_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> RevokeMembershipResponse:
    membership_repo = MembershipRepository(db)
    _require_project_manager(membership_repo, session.user_id, project_id)

    try:
        revoke_membership(
            db=db, actor_user_id=session.user_id, target_user_id=user_id, project_id=project_id,
        )
    except NotFound:
        raise _not_found() from None

    return RevokeMembershipResponse()


# ---------------------------------------------------------------------------
# List invitations for a project (T057)
# ---------------------------------------------------------------------------


class InvitationListItem(BaseModel):
    id: UUID
    invitee_user_id: UUID
    suggested_role: ProjectRole
    state: str
    proposed_at: datetime
    expires_at: datetime


class InvitationListResponse(BaseModel):
    invitations: list[InvitationListItem]


@router.get("/projects/{project_id}/invitations")
def list_project_invitations_route(
    project_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> InvitationListResponse:
    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, project_id) is None:
        raise _not_found()

    invitations = membership_repo.list_invitations_for_project(project_id)
    return InvitationListResponse(
        invitations=[
            InvitationListItem(
                id=inv.id,
                invitee_user_id=inv.invitee_user_id,
                suggested_role=inv.suggested_role,
                state=inv.state.value,
                proposed_at=inv.proposed_at,
                expires_at=inv.expires_at,
            )
            for inv in invitations
        ]
    )


# ---------------------------------------------------------------------------
# List project members
# ---------------------------------------------------------------------------


class MemberListItem(BaseModel):
    user_id: UUID
    email: str
    role: str
    approver: bool


class MemberListResponse(BaseModel):
    members: list[MemberListItem]


@router.get("/projects/{project_id}/members")
def list_project_members_route(
    project_id: UUID,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> MemberListResponse:
    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, project_id) is None:
        raise _not_found()

    user_repo = UserRepository(db)
    memberships = membership_repo.list_project_members(project_id)
    items = []
    for m in memberships:
        user = user_repo.get_by_id(m.user_id)
        assert user is not None  # FK-guaranteed: a membership always references a real user
        items.append(
            MemberListItem(user_id=m.user_id, email=user.email, role=m.role.value, approver=m.approver)
        )
    return MemberListResponse(members=items)


# ---------------------------------------------------------------------------
# List authorization audit events (T057)
# ---------------------------------------------------------------------------


class AuditEventItem(BaseModel):
    id: UUID
    event_type: str
    actor_user_id: UUID
    subject_user_id: UUID | None
    organization_id: UUID | None
    workspace_id: UUID | None
    project_id: UUID | None
    created_at: datetime


class AuditEventListResponse(BaseModel):
    events: list[AuditEventItem]


@router.get("/authorization-audit-events")
def list_authorization_audit_events_route(
    organization_id: UUID | None = None,
    session: SessionEntity = Depends(get_current_session),
    db=Depends(get_db),
) -> AuditEventListResponse:
    """List authorization audit events.

    Scoped server-side to Organizations the caller has membership in (FR-017, FR-019) — never
    client-filtered. `organization_id` narrows the listing to one Organization; omitting it
    returns the caller's events across every Organization they belong to, which is the shape
    the contract describes and what a user with more than one Organization needs.
    """
    membership_repo = MembershipRepository(db)
    if organization_id is not None:
        if not membership_repo.has_organization_membership(session.user_id, organization_id):
            raise _not_found()
        organization_ids = [organization_id]
    else:
        organization_ids = [
            org.id for org, _role in OrganizationRepository(db).list_for_user_with_role(session.user_id)
        ]

    events = [
        event
        for org_id in organization_ids
        for event in membership_repo.list_audit_events_for_organization(org_id)
    ]
    events.sort(key=lambda event: event.created_at, reverse=True)
    return AuditEventListResponse(
        events=[
            AuditEventItem(
                id=e.id,
                event_type=e.event_type.value,
                actor_user_id=e.actor_user_id,
                subject_user_id=e.subject_user_id,
                organization_id=e.organization_id,
                workspace_id=e.workspace_id,
                project_id=e.project_id,
                created_at=e.created_at,
            )
            for e in events
        ]
    )
