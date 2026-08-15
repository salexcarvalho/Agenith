"""Framework-free domain dataclasses for SpecKit Product Integration (feature 015,
Constitution VII).
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class SuggestionStatus(str, Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    DECLINED = "declined"


@dataclass(frozen=True)
class SpecKitContext:
    """A point-in-time, denormalized snapshot of approved Idea/Task content (FR-001/FR-003)."""

    id: uuid.UUID
    project_id: uuid.UUID
    content_snapshot: str
    assembled_by: uuid.UUID
    created_at: datetime
    submitted_for_export: bool
    approval_request_id: uuid.UUID | None


@dataclass(frozen=True)
class SpecKitDraftSuggestion:
    """An agent-suggested amendment to a context, requiring explicit acceptance (FR-004/FR-005)."""

    id: uuid.UUID
    context_id: uuid.UUID
    source_run_id: uuid.UUID | None
    suggested_content: str
    status: SuggestionStatus
    created_at: datetime


@dataclass(frozen=True)
class SpecKitExport:
    """An immutable, finalized export artifact, traceable to its authorizing approval (FR-011/FR-013)."""

    id: uuid.UUID
    project_id: uuid.UUID
    context_id: uuid.UUID
    approval_request_id: uuid.UUID | None
    export_content: str
    version_label: str
    created_at: datetime
