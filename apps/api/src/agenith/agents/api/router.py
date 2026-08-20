"""Agents/Skills/Runs API routes (feature 012).

Paths reflect the actual `main.py` router-registration convention (no `/api/` prefix — same
correction made by 009/010/011's contracts vs. their originally-drafted paths).

404 (non-enumerating) when the caller has no Project access at all (FR-011); 403 when Project
access is established but the specific capability (agent:enable/agent:run) is missing, per
contracts/agents-runs-api.md's literal PATCH-enablement 403 case, applied consistently to
run-start as well (no capability-check bypass for a mutating action, matching the codebase-wide
precedent that VIEWER never gets a mutation capability elsewhere in this RBAC matrix).
"""
from __future__ import annotations

import uuid
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.orm import Session as DbSession

from agenith.agents.application.create_grant import create_grant
from agenith.agents.application.delete_memory_record import delete_memory_record
from agenith.agents.application.enable_agent import disable_agent, enable_agent
from agenith.agents.application.get_run_timeline import get_run_timeline
from agenith.agents.application.retrieve_memory import (
    retrieve_cross_project_memory,
    retrieve_memory,
)
from agenith.agents.application.revoke_grant import revoke_grant
from agenith.agents.application.set_retention_policy import set_retention_policy
from agenith.agents.application.start_run import start_run
from agenith.agents.domain import catalog
from agenith.agents.domain.entities import AgentRun
from agenith.agents.domain.errors import (
    AgentNotEnabled,
    GrantAuthorityDenied,
    GrantNotFound,
    MemoryRecordNotFound,
    UnknownAgent,
)
from agenith.agents.infrastructure.repository import AgentRepository
from agenith.config import Settings
from agenith.identity.api.dependencies import get_current_session, get_db, get_settings_dep
from agenith.identity.domain.entities import Session as SessionEntity
from agenith.memberships.domain.capability_matrix import Capability, has_capability
from agenith.memberships.infrastructure.repository import MembershipRepository

router = APIRouter(tags=["agents"])


def _not_found() -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail={"error": {"code": "not_found"}})


def _forbidden(code: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail={"error": {"code": code}})


def _require_project_capability(
    membership_repo: MembershipRepository, user_id: uuid.UUID, project_id: uuid.UUID, capability: Capability
):
    membership = membership_repo.get_project_membership(user_id, project_id)
    if membership is None:
        raise _not_found()
    if not has_capability("project", membership.role, capability):
        raise _forbidden(f"{capability.value.replace(':', '_')}_forbidden")
    return membership


class SkillEntry(BaseModel):
    id: str
    name: str
    risk_class: str


class AgentEntry(BaseModel):
    id: str
    name: str
    version: str
    skills: list[SkillEntry]


@router.get("/agents/catalog")
def get_catalog_route() -> list[AgentEntry]:
    return [
        AgentEntry(
            id=a.id,
            name=a.name,
            version=a.version,
            skills=[SkillEntry(id=s.id, name=s.name, risk_class=s.risk_class) for s in a.skills],
        )
        for a in catalog.CATALOG
    ]


class EnablementResponse(BaseModel):
    agent_id: str
    enabled: bool
    enabled_by: uuid.UUID
    updated_at: datetime


@router.get("/projects/{project_id}/agents/enablements")
def list_enablements_route(
    project_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> list[EnablementResponse]:
    membership_repo = MembershipRepository(db)
    membership = membership_repo.get_project_membership(session.user_id, project_id)
    if membership is None:
        raise _not_found()

    repo = AgentRepository(db)
    return [
        EnablementResponse(agent_id=e.agent_id, enabled=e.enabled, enabled_by=e.enabled_by, updated_at=e.updated_at)
        for e in repo.list_enablements_for_project(project_id)
    ]


class EnablementRequest(BaseModel):
    enabled: bool


@router.patch("/projects/{project_id}/agents/enablements/{agent_id}")
def patch_enablement_route(
    project_id: uuid.UUID,
    agent_id: str,
    body: EnablementRequest,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> EnablementResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.AGENT_ENABLE)

    try:
        if body.enabled:
            enablement = enable_agent(db, session.user_id, project_id, agent_id)
        else:
            enablement = disable_agent(db, session.user_id, project_id, agent_id)
    except UnknownAgent:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "unknown_agent"}}) from None

    return EnablementResponse(
        agent_id=enablement.agent_id,
        enabled=enablement.enabled,
        enabled_by=enablement.enabled_by,
        updated_at=enablement.updated_at,
    )


class StartRunRequest(BaseModel):
    agent_id: str
    skill_id: str | None = None
    request_content: str


class RunSummaryResponse(BaseModel):
    id: uuid.UUID
    status: str
    agent_id: str
    skill_id: str | None
    requested_by: uuid.UUID
    created_at: datetime


def _run_to_summary(run: AgentRun) -> RunSummaryResponse:
    return RunSummaryResponse(
        id=run.id,
        status=run.status.value,
        agent_id=run.agent_id,
        skill_id=run.skill_id,
        requested_by=run.requested_by,
        created_at=run.created_at,
    )


@router.post("/projects/{project_id}/agents/runs", status_code=status.HTTP_201_CREATED)
def start_run_route(
    project_id: uuid.UUID,
    body: StartRunRequest,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
    settings: Settings = Depends(get_settings_dep),
) -> RunSummaryResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.AGENT_RUN)

    try:
        run = start_run(
            db,
            settings.AI_CREDENTIAL_ENCRYPTION_KEY,
            session.user_id,
            project_id,
            body.agent_id,
            body.skill_id,
            body.request_content,
        )
    except UnknownAgent:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "unknown_agent"}}) from None
    except AgentNotEnabled:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "agent_not_enabled"}}
        ) from None

    return _run_to_summary(run)


@router.get("/projects/{project_id}/agents/runs")
def list_runs_route(
    project_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> list[RunSummaryResponse]:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.AGENT_RUN_VIEW)

    repo = AgentRepository(db)
    return [_run_to_summary(r) for r in repo.list_runs_for_project(project_id)]


class StepResponse(BaseModel):
    id: uuid.UUID
    sequence: int
    kind: str
    description: str
    status: str
    usage_record_id: uuid.UUID | None


class ArtifactResponse(BaseModel):
    id: uuid.UUID
    step_id: uuid.UUID
    kind: str
    content: str


class RunTimelineResponse(BaseModel):
    id: uuid.UUID
    status: str
    agent_id: str
    skill_id: str | None
    model_provider: str | None
    model_id: str | None
    request_content: str
    context_summary: str | None
    final_outcome_summary: str | None
    steps: list[StepResponse]
    artifacts: list[ArtifactResponse]


@router.get("/projects/{project_id}/agents/runs/{run_id}")
def get_run_route(
    project_id: uuid.UUID,
    run_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> RunTimelineResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.AGENT_RUN_VIEW)

    timeline = get_run_timeline(db, run_id)
    if timeline is None or timeline.run.project_id != project_id:
        raise _not_found()

    run = timeline.run
    return RunTimelineResponse(
        id=run.id,
        status=run.status.value,
        agent_id=run.agent_id,
        skill_id=run.skill_id,
        model_provider=run.model_provider,
        model_id=run.model_id,
        request_content=run.request_content,
        context_summary=run.context_summary,
        final_outcome_summary=run.final_outcome_summary,
        steps=[
            StepResponse(
                id=s.id, sequence=s.sequence, kind=s.kind.value, description=s.description,
                status=s.status.value, usage_record_id=s.usage_record_id,
            )
            for s in timeline.steps
        ],
        artifacts=[
            ArtifactResponse(id=a.id, step_id=a.step_id, kind=a.kind, content=a.content)
            for a in timeline.artifacts
        ],
    )


# --- Project Memory (feature 014) ---


class MemoryRecordResponse(BaseModel):
    id: uuid.UUID
    content: str
    source_run_id: uuid.UUID | None
    source_agent_id: str | None
    created_at: datetime


def _memory_record_response(record) -> MemoryRecordResponse:
    return MemoryRecordResponse(
        id=record.id, content=record.content, source_run_id=record.source_run_id,
        source_agent_id=record.source_agent_id, created_at=record.created_at,
    )


@router.get("/projects/{project_id}/memory")
def get_project_memory_route(
    project_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> list[MemoryRecordResponse]:
    membership_repo = MembershipRepository(db)
    # Feature 037 (ADR-0015 §3): project memory is AI-internal context — gate reads on the
    # same capability that governs run visibility. Every pre-GUEST role has it; GUEST doesn't.
    _require_project_capability(
        membership_repo, session.user_id, project_id, Capability.AGENT_RUN_VIEW
    )

    records = retrieve_memory(db, project_id)
    return [_memory_record_response(r) for r in records]


@router.get("/projects/{project_id}/memory/from/{source_project_id}")
def get_cross_project_memory_route(
    project_id: uuid.UUID,
    source_project_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> list[MemoryRecordResponse]:
    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, project_id) is None:
        raise _not_found()

    records = retrieve_cross_project_memory(db, target_project_id=project_id, source_project_id=source_project_id)
    return [_memory_record_response(r) for r in records]


@router.delete("/projects/{project_id}/memory/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_memory_record_route(
    project_id: uuid.UUID,
    record_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> None:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.MEMORY_MANAGE)

    try:
        delete_memory_record(db, session.user_id, project_id, record_id)
    except MemoryRecordNotFound:
        raise _not_found() from None


class RetentionPolicyRequest(BaseModel):
    window_days: int | None


class RetentionPolicyResponse(BaseModel):
    project_id: uuid.UUID
    window_days: int | None


@router.put("/projects/{project_id}/memory/retention-policy")
def set_retention_policy_route(
    project_id: uuid.UUID,
    body: RetentionPolicyRequest,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> RetentionPolicyResponse:
    membership_repo = MembershipRepository(db)
    _require_project_capability(membership_repo, session.user_id, project_id, Capability.MEMORY_MANAGE)

    policy = set_retention_policy(db, session.user_id, project_id, body.window_days)
    return RetentionPolicyResponse(project_id=policy.project_id, window_days=policy.window_days)


class CreateGrantRequest(BaseModel):
    source_project_id: uuid.UUID
    target_project_id: uuid.UUID
    reason: str


class GrantResponse(BaseModel):
    id: uuid.UUID
    source_project_id: uuid.UUID
    target_project_id: uuid.UUID
    granted_by: uuid.UUID
    reason: str
    created_at: datetime
    revoked_at: datetime | None = None


@router.post("/memory/grants", status_code=status.HTTP_201_CREATED)
def create_grant_route(
    body: CreateGrantRequest,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> GrantResponse:
    try:
        grant = create_grant(db, session.user_id, body.source_project_id, body.target_project_id, body.reason)
    except GrantAuthorityDenied:
        raise _forbidden("grant_authority_denied") from None

    return GrantResponse(
        id=grant.id, source_project_id=grant.source_project_id, target_project_id=grant.target_project_id,
        granted_by=grant.granted_by, reason=grant.reason, created_at=grant.created_at,
    )


@router.delete("/memory/grants/{grant_id}", status_code=status.HTTP_204_NO_CONTENT)
def revoke_grant_route(
    grant_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> None:
    try:
        revoke_grant(db, session.user_id, grant_id)
    except GrantNotFound:
        raise _not_found() from None
    except GrantAuthorityDenied:
        raise _forbidden("grant_authority_denied") from None


@router.get("/projects/{project_id}/memory/grants")
def list_grants_route(
    project_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> list[GrantResponse]:
    membership_repo = MembershipRepository(db)
    if membership_repo.get_project_membership(session.user_id, project_id) is None:
        raise _not_found()

    repo = AgentRepository(db)
    return [
        GrantResponse(
            id=g.id, source_project_id=g.source_project_id, target_project_id=g.target_project_id,
            granted_by=g.granted_by, reason=g.reason, created_at=g.created_at, revoked_at=g.revoked_at,
        )
        for g in repo.list_grants_for_project(project_id)
    ]
