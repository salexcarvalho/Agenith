"""Connects a GitHub account/organization credential (feature 016, FR-001/FR-002,
research.md Decision 2 — reuses 010's Fernet mechanism, no new encryption primitive).
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.ai.infrastructure.encryption import CredentialCipher, mask
from agenith.integrations.github.domain.entities import GithubConnection
from agenith.integrations.github.domain.github_client import GithubClient
from agenith.integrations.github.infrastructure.repository import GithubRepository
from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType


def connect_account(
    db: DbSession, encryption_key: str, actor_user_id: uuid.UUID, organization_id: uuid.UUID, access_token: str
) -> GithubConnection:
    login = GithubClient().get_authenticated_user_login(access_token)

    repo = GithubRepository(db)
    existing = repo.get_active_connection(organization_id)
    if existing is not None:
        repo.revoke_connection(existing.id)

    cipher = CredentialCipher(encryption_key)
    connection = repo.create_connection(
        organization_id=organization_id,
        encrypted_credential=cipher.encrypt(access_token),
        masked_display=mask(access_token),
        github_account_login=login,
        connected_by=actor_user_id,
    )

    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.GITHUB_CONNECTION_CREATED,
        actor_user_id=actor_user_id,
        organization_id=organization_id,
        event_metadata={"connection_id": str(connection.id)},
    )
    return connection


def revoke_account(db: DbSession, actor_user_id: uuid.UUID, organization_id: uuid.UUID) -> None:
    repo = GithubRepository(db)
    existing = repo.get_active_connection(organization_id)
    if existing is None:
        return
    repo.revoke_connection(existing.id)
    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.GITHUB_CONNECTION_REVOKED,
        actor_user_id=actor_user_id,
        organization_id=organization_id,
        event_metadata={"connection_id": str(existing.id)},
    )
