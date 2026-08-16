"""Reactivate a deactivated user account, self-service or administrative (feature 025)."""
from __future__ import annotations

import uuid
from datetime import UTC, datetime

from agenith.identity.infrastructure.audit import AuditWriter
from agenith.identity.infrastructure.models import LifecycleStateEnum, UserModel
from agenith.identity.infrastructure.repository import UserRepository


def reactivate_account(
    users: UserRepository,
    audit: AuditWriter,
    target_user: UserModel,
    is_administrative: bool,
    actor_id: uuid.UUID | None,
) -> bool:
    """Reactivate `target_user` if eligible; a silent no-op otherwise (FR-007/FR-008/FR-009).

    Self-service reactivation (`is_administrative=False`) only succeeds when the account was
    self-deactivated (`deactivated_by_user_id == target_user.id`). Administrative
    reactivation — the API layer already verified the actor's Organization capability — always
    succeeds for an `inactive` account regardless of who deactivated it. A `deleted` or already
    `active` account never transitions (FR-009: deletion is terminal).

    Returns True if a transition actually happened (caller uses this to decide whether to
    surface a 404-equivalent for the administrative path, while the self-service path always
    responds identically to avoid account enumeration).
    """
    if target_user.lifecycle_state != LifecycleStateEnum.INACTIVE:
        return False

    if not is_administrative and target_user.deactivated_by_user_id != target_user.id:
        return False

    now = datetime.now(UTC)
    target_user.lifecycle_state = LifecycleStateEnum.ACTIVE
    target_user.deactivated_by_user_id = None
    target_user.lifecycle_changed_at = now
    users.save(target_user)

    audit.record(
        "account_reactivated",
        target_user.id,
        {
            "actor": "admin" if is_administrative else "self",
            "actor_user_id": str(actor_id) if actor_id else None,
        },
    )
    return True
