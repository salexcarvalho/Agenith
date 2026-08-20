"""Generate a task plan from an Idea's current Specification (feature 031, US1).

Third instance of the 029/030 generation discipline: cost-free guards, one Task Writing
Assistant run with a single gateway call, strict-JSON validation all-or-nothing, and
supersession of any pending plan in the same transaction. Generating creates no Task
(FR-003, ADR 0013).
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.agents.application.resolve_model import resolve_default_model
from agenith.agents.domain.entities import RunStatus, StepKind, StepStatus
from agenith.agents.infrastructure.repository import AgentRepository
from agenith.ai.application.invoke_gateway import invoke_gateway
from agenith.ai.domain.errors import ModelNotEligible, NoCredentialForProvider, ProviderCallFailed
from agenith.ideas.domain.errors import IdeaNotFound, NoModelConfiguredForIdea
from agenith.ideas.infrastructure.repository import IdeaRepository, IdeaSpecificationRepository
from agenith.projects.infrastructure.repository import ProjectRepository
from agenith.tasks.domain.entities import TaskPlan, TaskPlanStatus
from agenith.tasks.domain.errors import (
    InvalidPlanOutput,
    NoCurrentSpecification,
    PlanGenerationRunning,
)
from agenith.tasks.domain.task_plan_prompt import build_task_plan_prompt, parse_task_plan_output
from agenith.tasks.infrastructure.repository import TaskPlanRepository
from agenith.workspaces.infrastructure.repository import WorkspaceRepository

_ASSISTANT_AGENT_ID = "task-writing-assistant"


def generate_task_plan(
    db: DbSession,
    encryption_key: str,
    actor_user_id: uuid.UUID,
    project_id: uuid.UUID,
    idea_id: uuid.UUID,
) -> TaskPlan:
    idea = IdeaRepository(db).get_idea_by_id(idea_id)
    if idea is None or idea.project_id != project_id:
        raise IdeaNotFound(f"Idea {idea_id} not found")

    spec = IdeaSpecificationRepository(db).get_current(idea_id)
    if spec is None:
        raise NoCurrentSpecification()

    plan_repo = TaskPlanRepository(db)
    if plan_repo.get_generating(spec.id) is not None:
        raise PlanGenerationRunning()

    project = ProjectRepository(db).get_by_id(project_id)
    assert project is not None
    workspace = WorkspaceRepository(db).get_by_id(project.workspace_id)
    assert workspace is not None

    resolved = resolve_default_model(db, workspace.id, workspace.organization_id)
    if resolved is None:
        raise NoModelConfiguredForIdea()
    provider, model_id = resolved

    agent_repo = AgentRepository(db)
    run = agent_repo.create_run(
        project_id=project_id,
        requested_by=actor_user_id,
        agent_id=_ASSISTANT_AGENT_ID,
        skill_id="draft_task",
        request_content=f"Task plan from specification v{spec.version} of idea {idea.title}",
        context_summary=None,
        model_provider=provider,
        model_id=model_id,
    )

    prompt = build_task_plan_prompt(spec.sections)
    try:
        response, usage_record_id = invoke_gateway(
            db,
            encryption_key,
            actor_user_id,
            workspace.organization_id,
            workspace.id,
            project_id,
            provider,
            model_id,
            [{"role": "user", "content": prompt}],
        )
        entries = parse_task_plan_output(response.content)
    except (ProviderCallFailed, ModelNotEligible, NoCredentialForProvider, InvalidPlanOutput) as exc:
        step = agent_repo.add_step(
            run_id=run.id, sequence=1, kind=StepKind.GATEWAY_CALL,
            description="Task plan gateway call", status=StepStatus.FAILED,
        )
        agent_repo.add_artifact(step.id, "task_plan_error", str(exc))
        agent_repo.complete_run(run.id, RunStatus.FAILED, f"Task plan failed: {type(exc).__name__}")
        plan_repo.create_plan(
            project_id=project_id, specification_id=spec.id, run_id=run.id,
            generated_by=actor_user_id, status=TaskPlanStatus.FAILED,
        )
        db.commit()
        raise

    step = agent_repo.add_step(
        run_id=run.id, sequence=1, kind=StepKind.GATEWAY_CALL,
        description="Task plan gateway call", status=StepStatus.COMPLETED,
        usage_record_id=usage_record_id,
    )
    agent_repo.add_artifact(step.id, "task_plan_raw", response.content)
    agent_repo.complete_run(run.id, RunStatus.COMPLETED, f"Proposed {len(entries)} task(s)")

    plan_repo.supersede_proposed(spec.id)
    plan = plan_repo.create_plan(
        project_id=project_id, specification_id=spec.id, run_id=run.id,
        generated_by=actor_user_id, status=TaskPlanStatus.PROPOSED,
    )
    for position, entry in enumerate(entries, start=1):
        plan_repo.add_entry(plan.id, position, entry["title"], entry["description"], entry["priority"])

    db.commit()
    return plan
