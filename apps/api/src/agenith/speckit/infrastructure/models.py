from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, ForeignKey, Index, func
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from agenith.db.base import Base


class SpecKitContextModel(Base):
    __tablename__ = "speckit_contexts"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    content_snapshot: Mapped[str] = mapped_column(nullable=False)
    assembled_by: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now())
    submitted_for_export: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    # Denormalized reference to 013's ApprovalRequest — not a hard FK (011/014 precedent).
    approval_request_id: Mapped[uuid.UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)

    __table_args__ = (Index("ix_speckit_contexts_project_id", "project_id"),)


class SpecKitDraftSuggestionModel(Base):
    __tablename__ = "speckit_draft_suggestions"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    context_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("speckit_contexts.id"), nullable=False
    )
    # Denormalized reference to 012's AgentRun — not a hard FK (011/014 precedent).
    source_run_id: Mapped[uuid.UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    suggested_content: Mapped[str] = mapped_column(nullable=False)
    status: Mapped[str] = mapped_column(nullable=False, default="pending")
    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now())

    __table_args__ = (Index("ix_speckit_draft_suggestions_context_id", "context_id"),)


class SpecKitExportModel(Base):
    __tablename__ = "speckit_exports"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    context_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("speckit_contexts.id"), nullable=False
    )
    # Denormalized reference to 013's ApprovalRequest — not a hard FK (011/014 precedent). Null
    # when policy resolution was AUTO/SUPERVISED (no human decision exists to reference, FR-011
    # read practically as "traceable to what authorized it", not necessarily a human decision).
    approval_request_id: Mapped[uuid.UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    export_content: Mapped[str] = mapped_column(nullable=False)
    version_label: Mapped[str] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now())

    __table_args__ = (Index("ix_speckit_exports_project_id", "project_id"),)
