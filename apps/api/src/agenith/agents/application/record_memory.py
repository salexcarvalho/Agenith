"""Records a project-scoped MemoryRecord (feature 014, FR-001/FR-003/FR-013)."""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.agents.domain.entities import MemoryRecord, StepKind, StepStatus
from agenith.agents.infrastructure.repository import AgentRepository


def record_memory(
    db: DbSession,
    project_id: uuid.UUID,
    content: str,
    source_run_id: uuid.UUID | None = None,
    source_agent_id: str | None = None,
) -> MemoryRecord:
    """Writes a MemoryRecord scoped to `project_id` only — no parameter here can target a
    different Project (FR-013's structural cross-project-write rejection).

    If `source_run_id` is given, also logs a Step on that run so the write event is visible in
    the run's own audit/history (FR-003), not a separate untracked side channel.
    """
    repo = AgentRepository(db)
    record = repo.write_memory_record(
        project_id=project_id, content=content, source_run_id=source_run_id, source_agent_id=source_agent_id
    )

    if source_run_id is not None:
        existing_steps = repo.list_steps_for_run(source_run_id)
        repo.add_step(
            run_id=source_run_id,
            sequence=len(existing_steps) + 1,
            kind=StepKind.MEMORY_ACCESS,
            description=f"Wrote memory record {record.id}",
            status=StepStatus.COMPLETED,
        )

    return record
