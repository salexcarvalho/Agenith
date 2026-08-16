"""Permanently delete and anonymize a user account, self-service only (feature 025).

Deletion is exclusively self-service (spec Clarification Q1) — there is no administrative
delete path. An Organization ADMIN/OWNER may only deactivate another member's account
(deactivate_account.py); permanently destroying another person's identity and authored
history is out of scope, consistent with Constitution II and XI.
"""
from __future__ import annotations

import secrets
import uuid
from datetime import UTC, datetime

from sqlalchemy.orm import Session as DbSession

from agenith.identity.domain.errors import ConfirmationMismatch, LastActiveOwnerError
from agenith.identity.infrastructure.audit import AuditWriter
from agenith.identity.infrastructure.models import LifecycleStateEnum
from agenith.identity.infrastructure.repository import (
    SessionRepository,
    UserProfileRepository,
    UserRepository,
)
from agenith.memberships.infrastructure.repository import MembershipRepository

REQUIRED_CONFIRMATION = "DELETE"


def delete_account(
    db: DbSession,
    users: UserRepository,
    sessions: SessionRepository,
    profiles: UserProfileRepository,
    audit: AuditWriter,
    actor_id: uuid.UUID,
    confirmation: str,
) -> None:
    """Delete (anonymize) the caller's own account.

    Raises:
        ConfirmationMismatch: `confirmation` did not equal the required literal.
        LastActiveOwnerError: actor is the sole active OWNER of one or more Organizations.
    """
    if confirmation != REQUIRED_CONFIRMATION:
        raise ConfirmationMismatch()

    membership_repo = MembershipRepository(db)
    blocking_org_ids = membership_repo.list_organizations_where_sole_active_owner(actor_id)
    if blocking_org_ids:
        raise LastActiveOwnerError(blocking_org_ids)

    user = users.get_by_id(actor_id)
    assert user is not None

    # FR-012: the deletion audit entry must exist, with a live actor reference, before
    # personal data is overwritten below.
    audit.record("account_deletion_requested", actor_id, {"actor_user_id": str(actor_id)})

    now = datetime.now(UTC)
    user.email = f"deleted-{actor_id}@deleted.invalid"
    user.password_hash = secrets.token_hex(32)
    user.lifecycle_state = LifecycleStateEnum.DELETED
    user.deactivated_by_user_id = None
    user.lifecycle_changed_at = now
    users.save(user)

    profiles.upsert_profile(
        actor_id,
        display_name=None,
        display_name_provided=True,
        avatar_object_key=None,
        avatar_content_type=None,
        avatar_provided=True,
    )

    sessions.revoke_all_for_user(actor_id, now)

    audit.record("account_deleted", actor_id, {})
