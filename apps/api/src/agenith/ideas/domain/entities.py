from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class IdeaState(str, Enum):
    """Idea lifecycle states (feature 006, PRD §10, spec.md FR-004)."""

    DRAFT = "DRAFT"
    PROPOSED = "PROPOSED"
    IN_REVIEW = "IN_REVIEW"
    APPROVED = "APPROVED"
    PLANNED = "PLANNED"
    IN_EXECUTION = "IN_EXECUTION"
    DONE = "DONE"
    REJECTED = "REJECTED"
    ARCHIVED = "ARCHIVED"


TERMINAL_STATES = frozenset({IdeaState.DONE, IdeaState.REJECTED, IdeaState.ARCHIVED})


@dataclass(frozen=True)
class Idea:
    """An Idea within a Project (framework-free, feature 006)."""

    id: uuid.UUID
    project_id: uuid.UUID
    title: str
    description: str | None
    tags: list[str]
    state: IdeaState
    created_by: uuid.UUID
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class IdeaTransition:
    """One recorded lifecycle transition for an Idea (append-only, feature 006)."""

    id: uuid.UUID
    idea_id: uuid.UUID
    from_state: IdeaState
    to_state: IdeaState
    actor_user_id: uuid.UUID
    rationale: str | None
    created_at: datetime


@dataclass(frozen=True)
class IdeaComment:
    """A comment on an Idea (flat, no threading, feature 006)."""

    id: uuid.UUID
    idea_id: uuid.UUID
    author_user_id: uuid.UUID
    body: str
    created_at: datetime
    edited_at: datetime | None
    deleted_at: datetime | None


@dataclass(frozen=True)
class IdeaValidationArtifact:
    """Inert AI-validation extensibility point (FR-015, feature 006).

    No application code in this feature ever creates rows here.
    """

    id: uuid.UUID
    idea_id: uuid.UUID
    created_at: datetime


SPECIFICATION_SECTION_KEYS: tuple[str, ...] = (
    "objective",
    "scope",
    "functional_requirements",
    "non_functional_requirements",
    "acceptance_criteria",
    "architecture_notes",
    "dependencies",
    "risks",
    "implementation_outline",
)


class SpecificationStatus:
    """Lifecycle of a SpecificationVersion (feature 030, data-model.md)."""

    GENERATING = "generating"
    DRAFT = "draft"
    CURRENT = "current"
    SUPERSEDED = "superseded"
    DISCARDED = "discarded"
    FAILED = "failed"


@dataclass(frozen=True)
class SpecificationVersion:
    """One versioned, sectioned Specification attached to an Idea (feature 030).

    The bridge between a product idea and technical work: AI drafts it, a human edits
    and approves it (013-gated); approval supersedes the prior current version and
    drives the Idea's APPROVED→PLANNED transition. Approved versions are immutable."""

    id: uuid.UUID
    idea_id: uuid.UUID
    version: int
    status: str
    sections: dict[str, str]
    source_run_id: uuid.UUID | None
    approval_request_id: uuid.UUID | None
    created_by: uuid.UUID
    approved_by: uuid.UUID | None
    created_at: datetime
    updated_at: datetime
    approved_at: datetime | None
