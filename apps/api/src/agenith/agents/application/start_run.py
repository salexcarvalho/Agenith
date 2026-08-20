from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.agents.application.build_project_context import build_project_context
from agenith.agents.application.execute_step import execute_steps
from agenith.agents.application.record_audit_entry import record_audit_entry
from agenith.agents.application.record_memory import record_memory
from agenith.agents.application.resolve_model import resolve_fallback_model, resolve_model_for_agent
from agenith.agents.domain import catalog
from agenith.agents.domain.entities import AgentRun, RunStatus
from agenith.agents.domain.errors import AgentNotEnabled, UnknownAgent
from agenith.agents.infrastructure.repository import AgentRepository
from agenith.memberships.domain.entities import AuthorizationAuditEventType
from agenith.observability.correlation import execution_context
from agenith.projects.infrastructure.repository import ProjectRepository
from agenith.workspaces.infrastructure.repository import WorkspaceRepository


def start_run(
    db: DbSession,
    encryption_key: str,
    actor_user_id: uuid.UUID,
    project_id: uuid.UUID,
    agent_id: str,
    skill_id: str | None,
    request_content: str,
) -> AgentRun:
    if not catalog.agent_exists(agent_id):
        raise UnknownAgent(agent_id)

    repo = AgentRepository(db)
    if not repo.is_enabled(project_id, agent_id):
        raise AgentNotEnabled(agent_id)

    project = ProjectRepository(db).get_by_id(project_id)
    assert project is not None
    workspace = WorkspaceRepository(db).get_by_id(project.workspace_id)
    assert workspace is not None
    organization_id = workspace.organization_id
    workspace_id = workspace.id

    resolved_model = resolve_model_for_agent(db, workspace_id, organization_id, agent_id)
    model_provider, model_id = resolved_model if resolved_model is not None else (None, None)
    fallback_model = resolve_fallback_model(db, workspace_id, organization_id)

    run = repo.create_run(
        project_id=project_id,
        requested_by=actor_user_id,
        agent_id=agent_id,
        skill_id=skill_id,
        request_content=request_content,
        context_summary=None,
        model_provider=model_provider,
        model_id=model_id,
    )
    # feature 021 FR-008: every log line from here on carries `run_id` so this specific run can be
    # correlated with system-level telemetry — deliberately never redacted (it is a correlation
    # key, not a secret, data-model.md).
    with execution_context(run_id=str(run.id)):
        # Built after the run exists so the memory-read event (FR-003) can be logged against its
        # own Step history — 014's `build_project_context` extension needs a real `run_id`.
        context_summary = build_project_context(db, project_id, run_id=run.id)
        repo.update_run_context_summary(run.id, context_summary)

        record_audit_entry(
            db,
            AuthorizationAuditEventType.AGENT_RUN_STARTED,
            actor_user_id,
            project_id,
            event_metadata={"agent_id": agent_id, "run_id": str(run.id)},
        )

        try:
            any_step_failed = execute_steps(
                db,
                project_id,
                run.id,
                agent_id,
                request_content,
                encryption_key,
                actor_user_id,
                organization_id,
                workspace_id,
                model_provider,
                model_id,
                fallback_model,
            )
        except Exception as exc:  # noqa: BLE001 — normalize any unexpected step failure into a failed run, never a 500
            return repo.complete_run(run.id, RunStatus.FAILED, final_outcome_summary=f"Run failed: {exc}")

        if any_step_failed:
            return repo.complete_run(
                run.id, RunStatus.PARTIAL, final_outcome_summary="Run completed with a failed step."
            )

        completed = repo.complete_run(run.id, RunStatus.COMPLETED, final_outcome_summary="Run completed successfully.")
        # A completed run's outcome becomes durable Project memory for future runs to read (FR-001,
        # spec.md's "e.g., a completed run's summary" example) — logs its own memory-write Step (FR-003).
        record_memory(
            db,
            project_id,
            content=f"Run by {agent_id} completed. Outcome: {completed.final_outcome_summary}",
            source_run_id=run.id,
            source_agent_id=agent_id,
        )
        return completed
