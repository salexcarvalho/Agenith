from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Enum as SqlEnum
from sqlalchemy import ForeignKey, Index, Integer, String, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from agenith.db.base import Base
from agenith.ideas.domain.entities import IdeaState


class IdeaModel(Base):
    __tablename__ = "ideas"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("projects.id"), nullable=False
    )
    title: Mapped[str] = mapped_column(nullable=False)
    description: Mapped[str | None] = mapped_column(nullable=True)
    tags: Mapped[list[str] | None] = mapped_column(ARRAY(String), nullable=True)
    state: Mapped[IdeaState] = mapped_column(
        SqlEnum(IdeaState, values_callable=lambda enum_cls: [member.value for member in enum_cls], name="idea_state"),
        nullable=False,
        default=IdeaState.DRAFT,
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        nullable=False, server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (Index("ix_ideas_project_id", "project_id"),)


class IdeaTransitionModel(Base):
    __tablename__ = "idea_transitions"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    idea_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("ideas.id"), nullable=False
    )
    from_state: Mapped[IdeaState] = mapped_column(
        SqlEnum(IdeaState, values_callable=lambda enum_cls: [member.value for member in enum_cls], name="idea_state"),
        nullable=False,
    )
    to_state: Mapped[IdeaState] = mapped_column(
        SqlEnum(IdeaState, values_callable=lambda enum_cls: [member.value for member in enum_cls], name="idea_state"),
        nullable=False,
    )
    actor_user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    rationale: Mapped[str | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now())

    __table_args__ = (Index("ix_idea_transitions_idea_id", "idea_id"),)


class IdeaCommentModel(Base):
    __tablename__ = "idea_comments"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    idea_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("ideas.id"), nullable=False
    )
    author_user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    body: Mapped[str] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now())
    edited_at: Mapped[datetime | None] = mapped_column(nullable=True)
    deleted_at: Mapped[datetime | None] = mapped_column(nullable=True)

    __table_args__ = (Index("ix_idea_comments_idea_id", "idea_id"),)


class IdeaValidationArtifactModel(Base):
    """Inert AI-validation extensibility point (FR-015). No rows created by this feature."""

    __tablename__ = "idea_validation_artifacts"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    idea_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("ideas.id"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now())

    __table_args__ = (Index("ix_idea_validation_artifacts_idea_id", "idea_id"),)


class IdeaSpecificationModel(Base):
    """A versioned, sectioned Specification for an Idea (feature 030, data-model.md).

    Three partial/unique constraints carry the invariants: one generation in flight,
    one current specification, unique version numbers — schema, not application code."""

    __tablename__ = "idea_specifications"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    idea_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("ideas.id", ondelete="CASCADE"), nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    sections: Mapped[dict] = mapped_column(JSONB, nullable=False, default=dict)
    source_run_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("agent_runs.id"), nullable=True
    )
    approval_request_id: Mapped[uuid.UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    approved_by: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        nullable=False, server_default=func.now(), onupdate=func.now()
    )
    approved_at: Mapped[datetime | None] = mapped_column(nullable=True)

    __table_args__ = (
        Index("ix_idea_specifications_idea_id", "idea_id"),
        UniqueConstraint("idea_id", "version", name="uq_idea_specifications_idea_version"),
        Index(
            "uq_idea_specifications_one_generating",
            "idea_id",
            unique=True,
            postgresql_where=text("status = 'generating'"),
        ),
        Index(
            "uq_idea_specifications_one_current",
            "idea_id",
            unique=True,
            postgresql_where=text("status = 'current'"),
        ),
    )
