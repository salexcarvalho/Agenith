"""Transfer the OWNER role of an Organization to another existing member (feature 025)."""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType, OrganizationRole
from agenith.memberships.domain.errors import (
    NotOrganizationOwner,
    SelfTransferError,
    TransferTargetNotMember,
)
from agenith.memberships.infrastructure.repository import MembershipRepository


def transfer_ownership(
    db: DbSession,
    actor_user_id: uuid.UUID,
    organization_id: uuid.UUID,
    to_user_id: uuid.UUID,
) -> None:
    """Reassign the OWNER role from `actor_user_id` to `to_user_id` within one transaction.

    `actor_user_id` becomes ADMIN. This never reduces the active-OWNER count (a new OWNER is
    always assigned before the old one is demoted), so no last-active-OWNER guard applies here
    — but the OWNER rows are still row-locked to serialize with any concurrent deactivation
    attempt racing against the same Organization (research.md Decision 2).

    Raises:
        SelfTransferError: `to_user_id` equals `actor_user_id`.
        NotOrganizationOwner: `actor_user_id` does not currently hold OWNER in `organization_id`.
        TransferTargetNotMember: `to_user_id` is not a member of `organization_id`.
    """
    if to_user_id == actor_user_id:
        raise SelfTransferError()

    membership_repo = MembershipRepository(db)

    caller = membership_repo.get_organization_membership(actor_user_id, organization_id)
    if caller is None or caller.role != OrganizationRole.OWNER:
        raise NotOrganizationOwner()

    target = membership_repo.get_organization_membership(to_user_id, organization_id)
    if target is None:
        raise TransferTargetNotMember()

    # Row-lock the Organization's OWNER membership rows before mutating (see docstring).
    membership_repo.count_active_owners_for_update(organization_id)

    membership_repo.update_organization_membership_role(
        user_id=to_user_id,
        organization_id=organization_id,
        new_role=OrganizationRole.OWNER,
    )
    membership_repo.update_organization_membership_role(
        user_id=actor_user_id,
        organization_id=organization_id,
        new_role=OrganizationRole.ADMIN,
    )

    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.OWNERSHIP_TRANSFERRED,
        actor_user_id=actor_user_id,
        subject_user_id=to_user_id,
        organization_id=organization_id,
        event_metadata={"from_user_id": str(actor_user_id), "to_user_id": str(to_user_id)},
    )
