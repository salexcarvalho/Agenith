"""Thin wrapper recording an agents-module audit entry (feature 012, T009a, FR-018).

Reuses 004's shared `AuthorizationAuditEvent` mechanism (additive enum values, same precedent
established by 010/011) rather than introducing a new `AgentAuditEvent` table — the existing
table's shape (actor/subject/org/workspace/project scope + free-form metadata dict) already fits
this module's audit needs (enable/disable/run-start), and every prior feature's own credential/
model/override mutations reuse it the same way.
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType


def record_audit_entry(
    db: DbSession,
    event_type: AuthorizationAuditEventType,
    actor_user_id: uuid.UUID,
    project_id: uuid.UUID,
    event_metadata: dict | None = None,
) -> None:
    record_audit_event(
        db=db,
        event_type=event_type,
        actor_user_id=actor_user_id,
        project_id=project_id,
        event_metadata=event_metadata,
    )
