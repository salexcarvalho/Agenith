"""Executes an enabled agent's steps for a run (feature 012, FR-006/FR-007/FR-008/FR-009, US3
delegation).

Synchronous, no background job/queue (research.md Decision 2). This feature's agents operate
strictly within READ/GENERATE (FR-014) — no step here ever calls a write method belonging to any
other module's repository; every gateway invocation is 011's own GENERATE-classified action, and
output is always a discrete advisory Artifact (FR-015), never an applied action.

Model selection (research.md Decision 2, FR-006/FR-009): a run resolves the first enabled model in
the Project's Workspace's effective catalog and genuinely invokes 011's gateway with it, recording
the real `usage_record_id` this produces. If the Workspace has no enabled model, the run still
completes — no crash — but the Artifact notes that no model was configured and no gateway call is
attempted (there's nothing eligible to call).
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.agents.domain import catalog
from agenith.agents.domain.entities import StepKind, StepStatus
from agenith.agents.domain.orchestrator import suggest_delegation
from agenith.agents.infrastructure.repository import AgentRepository
from agenith.ai.application.invoke_gateway import invoke_gateway
from agenith.ai.domain.errors import ModelNotEligible, NoCredentialForProvider, ProviderCallFailed

_ORCHESTRATOR_AGENT_ID = "agenith-orchestrator"


def _no_model_configured_content(agent_name: str, request_content: str) -> str:
    return (
        f"[No model configured for this Workspace — {agent_name} could not generate output. "
        f"Regarding: {request_content}]"
    )


def _invoke_for_agent(
    db: DbSession,
    encryption_key: str,
    actor_user_id: uuid.UUID,
    organization_id: uuid.UUID,
    workspace_id: uuid.UUID,
    project_id: uuid.UUID | None,
    model_provider: str | None,
    model_id: str | None,
    agent_name: str,
    request_content: str,
    fallback_model: tuple[str, str] | None = None,
) -> tuple[str, uuid.UUID | None, StepStatus, str | None]:
    """Returns (artifact_content, usage_record_id, step_status, fallback_model_id_used).

    Feature 038 FR-004: when the primary invocation fails and the workspace policy names a
    fallback entry (different from the primary), exactly ONE retry runs against it, and the
    caller records which model actually answered."""
    if model_provider is None or model_id is None:
        return _no_model_configured_content(agent_name, request_content), None, StepStatus.COMPLETED, None

    messages = [{"role": "user", "content": f"[{agent_name}] {request_content}"}]
    try:
        response, usage_record_id = invoke_gateway(
            db,
            encryption_key,
            actor_user_id,
            organization_id,
            workspace_id,
            project_id,
            model_provider,
            model_id,
            messages=messages,
        )
        return response.content, usage_record_id, StepStatus.COMPLETED, None
    except (ModelNotEligible, NoCredentialForProvider, ProviderCallFailed) as exc:
        primary_error = exc

    if fallback_model is not None and fallback_model != (model_provider, model_id):
        fb_provider, fb_model_id = fallback_model
        try:
            response, usage_record_id = invoke_gateway(
                db,
                encryption_key,
                actor_user_id,
                organization_id,
                workspace_id,
                project_id,
                fb_provider,
                fb_model_id,
                messages=messages,
            )
            return response.content, usage_record_id, StepStatus.COMPLETED, fb_model_id
        except (ModelNotEligible, NoCredentialForProvider, ProviderCallFailed) as exc:
            return f"Gateway invocation failed (fallback also failed): {exc}", None, StepStatus.FAILED, fb_model_id
    return f"Gateway invocation failed: {primary_error}", None, StepStatus.FAILED, None


def execute_steps(
    db: DbSession,
    project_id: uuid.UUID,
    run_id: uuid.UUID,
    agent_id: str,
    request_content: str,
    encryption_key: str,
    actor_user_id: uuid.UUID,
    organization_id: uuid.UUID,
    workspace_id: uuid.UUID,
    model_provider: str | None,
    model_id: str | None,
    fallback_model: tuple[str, str] | None = None,
) -> bool:
    """Runs the agent's step(s) for this run, recording Step/Artifact rows as it goes.

    For the Orchestrator, first checks whether the request suggests delegating to a specialized
    agent; delegation only proceeds if that target is enabled for the Project (FR-013) — otherwise
    the Orchestrator falls back to acting on the request itself, with no delegation Step.

    Returns True if any Step failed (the caller uses this to mark the AgentRun PARTIAL rather than
    COMPLETED — a failed gateway call is never silently presented as a fully successful run).
    """
    repo = AgentRepository(db)
    agent = catalog.get_agent(agent_id)
    assert agent is not None
    sequence = 1

    def _invoke(agent_name: str) -> tuple[str, uuid.UUID | None, StepStatus, str | None]:
        return _invoke_for_agent(
            db,
            encryption_key,
            actor_user_id,
            organization_id,
            workspace_id,
            project_id,
            model_provider,
            model_id,
            agent_name,
            request_content,
            fallback_model,
        )

    if agent_id == _ORCHESTRATOR_AGENT_ID:
        target_agent_id = suggest_delegation(request_content)
        if target_agent_id is not None and repo.is_enabled(project_id, target_agent_id):
            target = catalog.get_agent(target_agent_id)
            assert target is not None
            repo.add_step(
                run_id=run_id,
                sequence=sequence,
                kind=StepKind.DELEGATION,
                description=f"Delegating to {target.name} (same requester/Project context, no elevated access)",
                status=StepStatus.COMPLETED,
            )
            sequence += 1
            content, usage_record_id, step_status, fallback_used = _invoke(target.name)
            description = f"{target.name} processed the delegated request"
            if fallback_used is not None:
                description += f" (fallback model used: {fallback_used})"
            step = repo.add_step(
                run_id=run_id,
                sequence=sequence,
                kind=StepKind.GATEWAY_CALL,
                description=description,
                status=step_status,
                usage_record_id=usage_record_id,
            )
            repo.add_artifact(step.id, kind="text_suggestion", content=content)
            return step_status == StepStatus.FAILED

    content, usage_record_id, step_status, fallback_used = _invoke(agent.name)
    description = f"{agent.name} processed the request"
    if fallback_used is not None:
        description += f" (fallback model used: {fallback_used})"
    step = repo.add_step(
        run_id=run_id,
        sequence=sequence,
        kind=StepKind.GATEWAY_CALL,
        description=description,
        status=step_status,
        usage_record_id=usage_record_id,
    )
    repo.add_artifact(step.id, kind="text_suggestion", content=content)
    return step_status == StepStatus.FAILED
