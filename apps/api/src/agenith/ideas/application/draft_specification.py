"""Draft a Specification from an APPROVED Idea via the Project Planner (feature 030, US1).

Same discipline as 029's trigger (research D2): cost-free guards first (idea state, busy,
no model), then a real Agent Run with one gateway call, strict-JSON output validated
all-or-nothing. Failures complete the run as FAILED and the version row as `failed` —
never a partial draft. Drafting never changes the Idea's state (approval does, US2).
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.agents.application.resolve_model import resolve_default_model
from agenith.agents.domain.entities import RunStatus, StepKind, StepStatus
from agenith.agents.infrastructure.repository import AgentRepository
from agenith.ai.application.invoke_gateway import invoke_gateway
from agenith.ai.domain.errors import ModelNotEligible, NoCredentialForProvider, ProviderCallFailed
from agenith.ideas.domain.entities import IdeaState, SpecificationStatus, SpecificationVersion
from agenith.ideas.domain.errors import (
    DraftGenerationRunning,
    IdeaNotApproved,
    IdeaNotFound,
    InvalidSpecificationOutput,
    NoModelConfiguredForIdea,
)
from agenith.ideas.domain.specification_prompt import (
    build_specification_prompt,
    parse_specification_output,
)
from agenith.ideas.infrastructure.repository import IdeaRepository, IdeaSpecificationRepository
from agenith.projects.infrastructure.repository import ProjectRepository
from agenith.workspaces.infrastructure.repository import WorkspaceRepository

_PLANNER_AGENT_ID = "project-planner"


def draft_specification(
    db: DbSession,
    encryption_key: str,
    actor_user_id: uuid.UUID,
    project_id: uuid.UUID,
    idea_id: uuid.UUID,
) -> SpecificationVersion:
    idea_repo = IdeaRepository(db)
    spec_repo = IdeaSpecificationRepository(db)

    idea = idea_repo.get_idea_by_id(idea_id)
    if idea is None or idea.project_id != project_id:
        raise IdeaNotFound(f"Idea {idea_id} not found")
    if idea.state != IdeaState.APPROVED:
        raise IdeaNotApproved(idea.state.value)
    if spec_repo.get_generating(idea_id) is not None:
        raise DraftGenerationRunning()

    project = ProjectRepository(db).get_by_id(project_id)
    assert project is not None
    workspace = WorkspaceRepository(db).get_by_id(project.workspace_id)
    assert workspace is not None

    resolved = resolve_default_model(db, workspace.id, workspace.organization_id)
    if resolved is None:
        raise NoModelConfiguredForIdea()
    provider, model_id = resolved

    comments = idea_repo.list_comments_for_idea(idea_id)
    digest = " | ".join(c.body[:200] for c in comments[:10])

    agent_repo = AgentRepository(db)
    run = agent_repo.create_run(
        project_id=project_id,
        requested_by=actor_user_id,
        agent_id=_PLANNER_AGENT_ID,
        skill_id="plan_project",
        request_content=f"Specification draft for idea: {idea.title}",
        context_summary=None,
        model_provider=provider,
        model_id=model_id,
    )

    version = spec_repo.next_version(idea_id)
    prompt = build_specification_prompt(idea.title, idea.description or "", digest)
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
        sections = parse_specification_output(response.content)
    except (
        ProviderCallFailed,
        ModelNotEligible,
        NoCredentialForProvider,
        InvalidSpecificationOutput,
    ) as exc:
        step = agent_repo.add_step(
            run_id=run.id, sequence=1, kind=StepKind.GATEWAY_CALL,
            description="Specification draft gateway call", status=StepStatus.FAILED,
        )
        agent_repo.add_artifact(step.id, "specification_error", str(exc))
        agent_repo.complete_run(run.id, RunStatus.FAILED, f"Draft failed: {type(exc).__name__}")
        spec_repo.create(
            idea_id=idea_id, version=version, status=SpecificationStatus.FAILED,
            sections={}, created_by=actor_user_id, source_run_id=run.id,
        )
        db.commit()
        raise

    step = agent_repo.add_step(
        run_id=run.id, sequence=1, kind=StepKind.GATEWAY_CALL,
        description="Specification draft gateway call", status=StepStatus.COMPLETED,
        usage_record_id=usage_record_id,
    )
    agent_repo.add_artifact(step.id, "specification_draft_raw", response.content)
    agent_repo.complete_run(run.id, RunStatus.COMPLETED, f"Specification draft v{version} for {idea.title}")

    draft = spec_repo.create(
        idea_id=idea_id, version=version, status=SpecificationStatus.DRAFT,
        sections=sections, created_by=actor_user_id, source_run_id=run.id,
    )
    db.commit()
    return draft
