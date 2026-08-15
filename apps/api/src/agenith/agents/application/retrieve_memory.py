"""Retrieves project-scoped (and, separately, grant-mediated cross-project) memory (feature 014,
FR-002/FR-003/FR-004/FR-005).
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.agents.domain.entities import MemoryRecord, StepKind, StepStatus
from agenith.agents.infrastructure.repository import AgentRepository


def retrieve_memory(db: DbSession, project_id: uuid.UUID, run_id: uuid.UUID | None = None) -> list[MemoryRecord]:
    """Same-Project memory only (FR-004/FR-005) — wraps `get_project_memory`, which has no
    parameter for any other Project (research.md Decision 1's structural guarantee).

    If `run_id` is given, logs a Step on that run for the read event (FR-003).
    """
    repo = AgentRepository(db)
    records = repo.get_project_memory(project_id)

    if run_id is not None:
        existing_steps = repo.list_steps_for_run(run_id)
        repo.add_step(
            run_id=run_id,
            sequence=len(existing_steps) + 1,
            kind=StepKind.MEMORY_ACCESS,
            description=f"Read {len(records)} memory record(s)",
            status=StepStatus.COMPLETED,
        )

    return records


def retrieve_cross_project_memory(
    db: DbSession, target_project_id: uuid.UUID, source_project_id: uuid.UUID, run_id: uuid.UUID | None = None
) -> list[MemoryRecord]:
    """Grant-mediated cross-project retrieval — the ONLY cross-project read path (FR-005/FR-006),
    empty (never an error) if no active grant exists. Every successful read under a grant is
    logged by the repository method itself (FR-007).
    """
    repo = AgentRepository(db)
    return repo.get_granted_cross_project_memory(
        target_project_id=target_project_id, source_project_id=source_project_id, accessed_by_run_id=run_id
    )
