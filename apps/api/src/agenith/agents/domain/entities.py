"""Framework-free domain entities for Agents/Skills/Runs (feature 012, Constitution VII)."""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class RunStatus(str, Enum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIAL = "partial"


class StepKind(str, Enum):
    AGENT_ACTION = "agent_action"
    DELEGATION = "delegation"
    GATEWAY_CALL = "gateway_call"
    MEMORY_ACCESS = "memory_access"


class StepStatus(str, Enum):
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass(frozen=True)
class AgentEnablement:
    id: uuid.UUID
    project_id: uuid.UUID
    agent_id: str
    enabled: bool
    enabled_by: uuid.UUID
    updated_at: datetime


@dataclass(frozen=True)
class AgentRun:
    id: uuid.UUID
    project_id: uuid.UUID
    requested_by: uuid.UUID
    agent_id: str
    skill_id: str | None
    model_provider: str | None
    model_id: str | None
    request_content: str
    status: RunStatus
    context_summary: str | None
    final_outcome_summary: str | None
    created_at: datetime
    completed_at: datetime | None


@dataclass(frozen=True)
class Step:
    id: uuid.UUID
    run_id: uuid.UUID
    sequence: int
    kind: StepKind
    description: str
    status: StepStatus
    usage_record_id: uuid.UUID | None
    created_at: datetime


@dataclass(frozen=True)
class Artifact:
    id: uuid.UUID
    step_id: uuid.UUID
    kind: str
    content: str
    created_at: datetime


@dataclass(frozen=True)
class MemoryRecord:
    """Feature 014. `source_run_id` is a denormalized reference to `AgentRun`, not a hard FK
    (mirrors 011's `AiUsageRecord` decoupling precedent)."""

    id: uuid.UUID
    project_id: uuid.UUID
    content: str
    source_run_id: uuid.UUID | None
    source_agent_id: str | None
    created_at: datetime
    deleted_at: datetime | None


@dataclass(frozen=True)
class MemoryAccessGrant:
    """Feature 014. `revoked_at is None` means active (presence/absence-as-state, 010's precedent)."""

    id: uuid.UUID
    source_project_id: uuid.UUID
    target_project_id: uuid.UUID
    granted_by: uuid.UUID
    reason: str
    created_at: datetime
    revoked_at: datetime | None
    revoked_by: uuid.UUID | None


@dataclass(frozen=True)
class MemoryRetentionPolicy:
    """Feature 014. One policy per Project. `window_days is None` means retain indefinitely."""

    project_id: uuid.UUID
    window_days: int | None
    set_by: uuid.UUID
    updated_at: datetime
