"""Revokes a cross-project memory access grant (feature 014, FR-008).

Sets `revoked_at` — never a hard delete, preserving the audit trail. Denies immediately: any
retrieval attempt after this commits sees the grant as inactive, no grace period (SC-004).
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.agents.application.create_grant import _has_dual_scope_authority
from agenith.agents.application.record_audit_entry import record_audit_entry
from agenith.agents.domain.entities import MemoryAccessGrant
from agenith.agents.domain.errors import GrantAuthorityDenied, GrantNotFound
from agenith.agents.infrastructure.repository import AgentRepository
from agenith.memberships.domain.entities import AuthorizationAuditEventType


def revoke_grant(db: DbSession, actor_user_id: uuid.UUID, grant_id: uuid.UUID) -> MemoryAccessGrant:
    repo = AgentRepository(db)
    grant = repo.get_grant_by_id(grant_id)
    if grant is None or grant.revoked_at is not None:
        raise GrantNotFound()

    if not _has_dual_scope_authority(db, actor_user_id, grant.source_project_id, grant.target_project_id):
        raise GrantAuthorityDenied()

    revoked = repo.revoke_grant(grant_id=grant_id, revoked_by=actor_user_id)
    record_audit_entry(
        db,
        AuthorizationAuditEventType.MEMORY_GRANT_REVOKED,
        actor_user_id,
        grant.source_project_id,
        event_metadata={"target_project_id": str(grant.target_project_id), "grant_id": str(grant_id)},
    )
    return revoked
