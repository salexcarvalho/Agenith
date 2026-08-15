from __future__ import annotations

import uuid
from dataclasses import dataclass

from sqlalchemy.orm import Session as DbSession

from agenith.agents.domain.entities import AgentRun, Artifact, Step
from agenith.agents.infrastructure.repository import AgentRepository


@dataclass(frozen=True)
class RunTimeline:
    run: AgentRun
    steps: list[Step]
    artifacts: list[Artifact]


def get_run_timeline(db: DbSession, run_id: uuid.UUID) -> RunTimeline | None:
    repo = AgentRepository(db)
    run = repo.get_run_by_id(run_id)
    if run is None:
        return None
    steps = repo.list_steps_for_run(run_id)
    artifacts = repo.list_artifacts_for_steps([s.id for s in steps])
    return RunTimeline(run=run, steps=steps, artifacts=artifacts)
