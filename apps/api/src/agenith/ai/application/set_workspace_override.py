"""Workspace OWNER/ADMIN narrows (disables) an Organization-enabled model for their Workspace only.

FR-012 "never widen" invariant: the override table only ever stores *disabled* rows (research.md
Decision 3) — there is no widen operation to guard against structurally. FR-013: rejected without
granted permission.
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.ai.domain.entities import AiWorkspaceModelOverride
from agenith.ai.domain.errors import CatalogEntryNotFound, OverrideNotPermitted
from agenith.ai.infrastructure.repository import AiCatalogRepository
from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType


def _require_permitted(repo: AiCatalogRepository, workspace_id: uuid.UUID) -> None:
    permission = repo.get_override_permission(workspace_id)
    if permission is None or not permission.override_permitted:
        raise OverrideNotPermitted(workspace_id)


def set_workspace_override(
    db: DbSession,
    actor_user_id: uuid.UUID,
    organization_id: uuid.UUID,
    workspace_id: uuid.UUID,
    catalog_entry_id: uuid.UUID,
) -> AiWorkspaceModelOverride:
    repo = AiCatalogRepository(db)
    _require_permitted(repo, workspace_id)

    entry = repo.get_catalog_entry(catalog_entry_id)
    if entry is None or entry.organization_id != organization_id:
        raise CatalogEntryNotFound(catalog_entry_id)

    override = repo.set_override(
        workspace_id=workspace_id, catalog_entry_id=catalog_entry_id, disabled_by=actor_user_id
    )
    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.AI_WORKSPACE_OVERRIDE_SET,
        actor_user_id=actor_user_id,
        organization_id=organization_id,
        workspace_id=workspace_id,
        event_metadata={"catalog_entry_id": str(catalog_entry_id)},
    )
    return override


def remove_workspace_override(
    db: DbSession,
    actor_user_id: uuid.UUID,
    organization_id: uuid.UUID,
    workspace_id: uuid.UUID,
    catalog_entry_id: uuid.UUID,
) -> None:
    repo = AiCatalogRepository(db)
    _require_permitted(repo, workspace_id)

    repo.remove_override(workspace_id=workspace_id, catalog_entry_id=catalog_entry_id)
    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.AI_WORKSPACE_OVERRIDE_REMOVED,
        actor_user_id=actor_user_id,
        organization_id=organization_id,
        workspace_id=workspace_id,
        event_metadata={"catalog_entry_id": str(catalog_entry_id)},
    )
