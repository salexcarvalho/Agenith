"""Deactivate a user account, self-service or administrative (feature 025)."""
from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session as DbSession

from agenith.identity.domain.errors import LastActiveOwnerError
from agenith.identity.infrastructure.audit import AuditWriter
from agenith.identity.infrastructure.models import LifecycleStateEnum
from agenith.identity.infrastructure.repository import SessionRepository, UserRepository
from agenith.memberships.infrastructure.repository import MembershipRepository


def deactivate_account(
    db: DbSession,
    users: UserRepository,
    sessions: SessionRepository,
    audit: AuditWriter,
    actor_id: uuid.UUID,
    target_user_id: uuid.UUID,
) -> None:
    """Deactivate `target_user_id`'s account.

    `actor_id == target_user_id` is self-service deactivation. Any other `actor_id` is an
    administrative deactivation; the API layer is responsible for verifying the actor holds
    `Capability.ASSIGN_ORG_ROLE` in an Organization the target belongs to before calling this
    — this function does not re-check that capability.

    Raises:
        LastActiveOwnerError: target is the sole active OWNER of one or more Organizations.
    """
    membership_repo = MembershipRepository(db)
    blocking_org_ids = membership_repo.list_organizations_where_sole_active_owner(target_user_id)
    if blocking_org_ids:
        raise LastActiveOwnerError(blocking_org_ids)

    user = users.get_by_id(target_user_id)
    assert user is not None

    now = datetime.now(UTC)
    user.lifecycle_state = LifecycleStateEnum.INACTIVE
    user.deactivated_by_user_id = actor_id
    user.lifecycle_changed_at = now
    users.save(user)

    sessions.revoke_all_for_user(target_user_id, now)

    audit.record(
        "account_deactivated",
        target_user_id,
        {
            "actor": "self" if actor_id == target_user_id else "admin",
            "actor_user_id": str(actor_id),
        },
    )
