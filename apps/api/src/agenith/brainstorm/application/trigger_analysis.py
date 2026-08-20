"""Trigger an AI analysis of a Project's brainstorm board (feature 029, US1).

Order of operations (spec FR-002/FR-015/FR-016/FR-019/FR-020, research D2/D3/D5):

1. Guards that spend nothing: empty board, board over the cap, busy (schema-enforced),
   no enabled model — all rejected before any run or provider call exists.
2. A real Agent Run (012) attributed to the Idea Analyst is created, the whole board is
   sent to the gateway (011) in one call, and the strict-JSON response is validated
   all-or-nothing.
3. Only a fully valid response persists a proposal; it supersedes any prior `proposed`
   analysis in the same transaction. Failures complete the run as FAILED and the
   analysis row as `failed` — never a partial proposal.

Producing a proposal never touches lanes, cards or Idea states (FR-006).
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.agents.application.resolve_model import resolve_default_model
from agenith.agents.domain.entities import RunStatus, StepKind, StepStatus
from agenith.agents.infrastructure.repository import AgentRepository
from agenith.ai.application.invoke_gateway import invoke_gateway
from agenith.ai.domain.errors import ModelNotEligible, NoCredentialForProvider, ProviderCallFailed
from agenith.brainstorm.application.get_or_create_canvas import get_or_create_canvas
from agenith.brainstorm.domain.analysis_prompt import (
    BOARD_ANALYSIS_CARD_CAP,
    DEFAULT_GROUPS,
    AnalysisCardInput,
    build_analysis_prompt,
    parse_analysis_output,
)
from agenith.brainstorm.domain.entities import AnalysisStatus, BoardAnalysis
from agenith.brainstorm.domain.errors import (
    AnalysisRunning,
    BoardEmpty,
    BoardTooLarge,
    InvalidModelOutput,
    NoModelConfigured,
)
from agenith.brainstorm.infrastructure.repository import BrainstormRepository
from agenith.ideas.infrastructure.repository import IdeaRepository
from agenith.projects.infrastructure.repository import ProjectRepository
from agenith.tasks.domain.ordering import rank_between
from agenith.workspaces.infrastructure.repository import WorkspaceRepository

_ANALYST_AGENT_ID = "idea-analyst"


def _card_inputs(db: DbSession, repo: BrainstormRepository, canvas_id: uuid.UUID) -> list[AnalysisCardInput]:
    idea_repo = IdeaRepository(db)
    inputs: list[AnalysisCardInput] = []
    for card in repo.list_cards(canvas_id):
        idea = idea_repo.get_idea_by_id(card.idea_id)
        comments = idea_repo.list_comments_for_idea(card.idea_id) if idea else []
        digest = " | ".join(c.body[:200] for c in comments[:10])
        inputs.append(
            AnalysisCardInput(
                card_id=card.id,
                title=idea.title if idea else "",
                description=(idea.description or "") if idea else "",
                comments_digest=digest,
            )
        )
    return inputs


def trigger_analysis(
    db: DbSession,
    encryption_key: str,
    actor_user_id: uuid.UUID,
    project_id: uuid.UUID,
) -> BoardAnalysis:
    repo = BrainstormRepository(db)
    canvas = get_or_create_canvas(db, project_id)

    if repo.get_running_analysis(project_id) is not None:
        raise AnalysisRunning()

    cards = _card_inputs(db, repo, canvas.id)
    if not cards:
        raise BoardEmpty()
    if len(cards) > BOARD_ANALYSIS_CARD_CAP:
        raise BoardTooLarge(len(cards), BOARD_ANALYSIS_CARD_CAP)

    project = ProjectRepository(db).get_by_id(project_id)
    assert project is not None
    workspace = WorkspaceRepository(db).get_by_id(project.workspace_id)
    assert workspace is not None

    resolved = resolve_default_model(db, workspace.id, workspace.organization_id)
    if resolved is None:
        raise NoModelConfigured()
    provider, model_id = resolved

    agent_repo = AgentRepository(db)
    run = agent_repo.create_run(
        project_id=project_id,
        requested_by=actor_user_id,
        agent_id=_ANALYST_AGENT_ID,
        skill_id="analyze_idea",
        request_content=f"Board analysis of {len(cards)} card(s)",
        context_summary=None,
        model_provider=provider,
        model_id=model_id,
    )

    prompt = build_analysis_prompt(cards)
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
        classifications = parse_analysis_output(response.content, {c.card_id for c in cards})
    except (ProviderCallFailed, ModelNotEligible, NoCredentialForProvider, InvalidModelOutput) as exc:
        step = agent_repo.add_step(
            run_id=run.id, sequence=1, kind=StepKind.GATEWAY_CALL,
            description="Board analysis gateway call", status=StepStatus.FAILED,
        )
        agent_repo.add_artifact(step.id, "analysis_error", str(exc))
        agent_repo.complete_run(run.id, RunStatus.FAILED, f"Board analysis failed: {type(exc).__name__}")
        analysis = repo.create_analysis(
            project_id=project_id, canvas_id=canvas.id, run_id=run.id,
            triggered_by=actor_user_id, status=AnalysisStatus.FAILED,
        )
        db.commit()
        raise

    step = agent_repo.add_step(
        run_id=run.id, sequence=1, kind=StepKind.GATEWAY_CALL,
        description="Board analysis gateway call", status=StepStatus.COMPLETED,
        usage_record_id=usage_record_id,
    )
    agent_repo.add_artifact(step.id, "board_analysis_raw", response.content)
    agent_repo.complete_run(
        run.id, RunStatus.COMPLETED, f"Proposed classification for {len(cards)} card(s)"
    )

    # FR-019: the new proposal becomes the single applicable one.
    repo.supersede_current(project_id)
    analysis = repo.create_analysis(
        project_id=project_id, canvas_id=canvas.id, run_id=run.id,
        triggered_by=actor_user_id, status=AnalysisStatus.PROPOSED,
    )

    group_ids: dict[str, uuid.UUID] = {}
    previous_rank: str | None = None
    for name in DEFAULT_GROUPS:
        rank = rank_between(previous_rank, None)
        group = repo.add_analysis_group(analysis.id, name, rank)
        group_ids[name] = group.id
        previous_rank = rank

    for item in classifications:
        repo.add_analysis_entry(analysis.id, group_ids[item.group], item.card_id, item.justification)

    db.commit()
    return analysis
