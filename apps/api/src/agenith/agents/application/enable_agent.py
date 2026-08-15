from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.agents.application.record_audit_entry import record_audit_entry
from agenith.agents.domain import catalog
from agenith.agents.domain.entities import AgentEnablement
from agenith.agents.domain.errors import UnknownAgent
from agenith.agents.infrastructure.repository import AgentRepository
from agenith.memberships.domain.entities import AuthorizationAuditEventType


def enable_agent(
    db: DbSession, actor_user_id: uuid.UUID, project_id: uuid.UUID, agent_id: str
) -> AgentEnablement:
    if not catalog.agent_exists(agent_id):
        raise UnknownAgent(agent_id)

    repo = AgentRepository(db)
    enablement = repo.upsert_enablement(project_id, agent_id, enabled=True, actor_user_id=actor_user_id)
    record_audit_entry(
        db,
        AuthorizationAuditEventType.AGENT_ENABLED,
        actor_user_id,
        project_id,
        event_metadata={"agent_id": agent_id},
    )
    return enablement


def disable_agent(
    db: DbSession, actor_user_id: uuid.UUID, project_id: uuid.UUID, agent_id: str
) -> AgentEnablement:
    if not catalog.agent_exists(agent_id):
        raise UnknownAgent(agent_id)

    repo = AgentRepository(db)
    enablement = repo.upsert_enablement(project_id, agent_id, enabled=False, actor_user_id=actor_user_id)
    record_audit_entry(
        db,
        AuthorizationAuditEventType.AGENT_DISABLED,
        actor_user_id,
        project_id,
        event_metadata={"agent_id": agent_id},
    )
    return enablement
