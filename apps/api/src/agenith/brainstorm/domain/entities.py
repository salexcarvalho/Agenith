"""Framework-free domain entities for the Brainstorm canvas (feature 009, Constitution VII)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class BrainstormCanvas:
    """One canvas per Project (data-model.md)."""

    id: uuid.UUID
    project_id: uuid.UUID
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class BrainstormCard:
    """A positioned card on a canvas, referencing exactly one Idea (006)."""

    id: uuid.UUID
    canvas_id: uuid.UUID
    idea_id: uuid.UUID
    position_x: float
    position_y: float
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime
    ai_validation_ref: uuid.UUID | None
    lane_id: uuid.UUID | None = None


@dataclass(frozen=True)
class BrainstormLane:
    """A named, orderable group on a Brainstorm canvas (feature 028).

    A lane is a named, orderable group scoped to one Project's Brainstorm board.
    Cards may be assigned to at most one lane; unassigned cards appear in the
    default "unassigned" group.
    """

    id: uuid.UUID
    canvas_id: uuid.UUID
    name: str
    position: str
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class BrainstormEdge:
    """A relation between two cards on the same canvas (FR-006/FR-007)."""

    id: uuid.UUID
    canvas_id: uuid.UUID
    from_card_id: uuid.UUID
    to_card_id: uuid.UUID
    created_by: uuid.UUID
    created_at: datetime


class AnalysisStatus:
    """Lifecycle of a BoardAnalysis (feature 029, data-model.md state machine)."""

    RUNNING = "running"
    PROPOSED = "proposed"
    APPLIED = "applied"
    DISMISSED = "dismissed"
    SUPERSEDED = "superseded"
    FAILED = "failed"


class EntryResolution:
    """Per-card resolution within a proposal (feature 029)."""

    PENDING = "pending"
    ACCEPTED = "accepted"
    REJECTED = "rejected"
    SKIPPED = "skipped"


@dataclass(frozen=True)
class BoardAnalysis:
    """One AI analysis of a Project's board (feature 029).

    Inert by design: producing an analysis never mutates lanes or cards — only a human
    apply does (spec FR-006/FR-009). At most one row per project is `running` or
    `proposed`, enforced by a partial unique index (FR-019/FR-020)."""

    id: uuid.UUID
    project_id: uuid.UUID
    canvas_id: uuid.UUID
    run_id: uuid.UUID
    status: str
    triggered_by: uuid.UUID
    applied_by: uuid.UUID | None
    approval_request_id: uuid.UUID | None
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class AnalysisGroup:
    """A proposed triage group; `lane_id` is set when materialized (feature 029)."""

    id: uuid.UUID
    analysis_id: uuid.UUID
    name: str
    position: str
    lane_id: uuid.UUID | None


@dataclass(frozen=True)
class AnalysisEntry:
    """One card's classification within an analysis (feature 029, FR-004)."""

    id: uuid.UUID
    analysis_id: uuid.UUID
    group_id: uuid.UUID
    card_id: uuid.UUID
    justification: str
    resolution: str
    resolved_at: datetime | None
