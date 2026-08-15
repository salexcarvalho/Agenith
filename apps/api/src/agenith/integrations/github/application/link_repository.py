"""Links a Project to a repository under the Organization's connected GitHub account
(feature 016, FR-003/FR-004)."""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.integrations.github.domain.entities import GithubRepositoryLink
from agenith.integrations.github.domain.errors import NoActiveConnection
from agenith.integrations.github.infrastructure.repository import GithubRepository
from agenith.memberships.application.record_audit_event import record_audit_event
from agenith.memberships.domain.entities import AuthorizationAuditEventType


def link_repository(
    db: DbSession,
    actor_user_id: uuid.UUID,
    organization_id: uuid.UUID,
    project_id: uuid.UUID,
    repository_owner: str,
    repository_name: str,
) -> GithubRepositoryLink:
    repo = GithubRepository(db)
    connection = repo.get_active_connection(organization_id)
    if connection is None:
        raise NoActiveConnection()

    link = repo.create_repository_link(
        project_id=project_id,
        connection_id=connection.id,
        repository_owner=repository_owner,
        repository_name=repository_name,
        linked_by=actor_user_id,
    )
    record_audit_event(
        db=db,
        event_type=AuthorizationAuditEventType.GITHUB_REPOSITORY_LINKED,
        actor_user_id=actor_user_id,
        project_id=project_id,
        event_metadata={"link_id": str(link.id), "repository": f"{repository_owner}/{repository_name}"},
    )
    return link
