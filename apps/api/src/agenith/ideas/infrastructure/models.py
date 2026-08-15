from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Enum as SqlEnum
from sqlalchemy import ForeignKey, Index, String, func
from sqlalchemy.dialects.postgresql import ARRAY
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
