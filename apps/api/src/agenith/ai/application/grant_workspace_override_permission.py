"""Organization OWNER grants/revokes Workspace override permission (FR-011)."""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.ai.domain.entities import WorkspaceOverridePermission
from agenith.ai.infrastructure.repository import AiCatalogRepository
from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType


def grant_workspace_override_permission(
    db: DbSession,
    actor_user_id: uuid.UUID,
    organization_id: uuid.UUID,
    workspace_id: uuid.UUID,
    permitted: bool,
) -> WorkspaceOverridePermission:
    permission = AiCatalogRepository(db).set_override_permission(
        workspace_id=workspace_id, permitted=permitted, granted_by=actor_user_id
    )
    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.AI_WORKSPACE_OVERRIDE_PERMISSION_CHANGED,
        actor_user_id=actor_user_id,
        organization_id=organization_id,
        workspace_id=workspace_id,
        event_metadata={"permitted": permitted},
    )
    return permission
