from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import ForeignKey, Index, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from agenith.db.base import Base


class GithubConnectionModel(Base):
    __tablename__ = "github_connections"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False
    )
    encrypted_credential: Mapped[bytes] = mapped_column(nullable=False)
    masked_display: Mapped[str] = mapped_column(nullable=False)
    github_account_login: Mapped[str] = mapped_column(nullable=False)
    connected_by: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now())
    revoked_at: Mapped[datetime | None] = mapped_column(nullable=True)
    # feature 033: HMAC secret for inbound webhooks, wrapped with the same Fernet key as the credential
    encrypted_webhook_secret: Mapped[bytes | None] = mapped_column(nullable=True)

    __table_args__ = (
        Index(
            "uq_github_connection_active_org",
            "organization_id",
            unique=True,
            postgresql_where="revoked_at IS NULL",
        ),
    )


class GithubRepositoryLinkModel(Base):
    __tablename__ = "github_repository_links"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("projects.id"), nullable=False)
    connection_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("github_connections.id"), nullable=False
    )
    repository_owner: Mapped[str] = mapped_column(nullable=False)
    repository_name: Mapped[str] = mapped_column(nullable=False)
    linked_by: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now())

    __table_args__ = (
        Index("ix_github_repository_links_project_id", "project_id"),
        UniqueConstraint(
            "project_id", "repository_owner", "repository_name", name="uq_github_repository_link_project_repo"
        ),
    )


class WebhookDeliveryModel(Base):
    """Feature 033 — idempotency record: one row per GitHub delivery id ever accepted.
    A replayed delivery hits the unique constraint and produces zero side effects."""

    __tablename__ = "webhook_deliveries"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False
    )
    delivery_id: Mapped[str] = mapped_column(nullable=False)
    event: Mapped[str] = mapped_column(nullable=False)
    outcome: Mapped[str] = mapped_column(nullable=False)
    received_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("delivery_id", name="uq_webhook_deliveries_delivery_id"),
        Index("ix_webhook_deliveries_organization_id", "organization_id"),
    )


class GithubRefItemModel(Base):
    """Feature 033 — mirrored PR/commit/check attached to a task_github_refs link.
    Pure reflection of GitHub state (ADR-0014 §1); never a Task domain field."""

    __tablename__ = "github_ref_items"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ref_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("task_github_refs.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(nullable=False)  # pr | commit | check
    identifier: Mapped[str] = mapped_column(nullable=False)  # PR number / sha / check name
    url: Mapped[str | None] = mapped_column(nullable=True)
    state: Mapped[str | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        nullable=False, server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        UniqueConstraint("ref_id", "kind", "identifier", name="uq_github_ref_items_ref_kind_identifier"),
        Index("ix_github_ref_items_ref_id", "ref_id"),
    )


class ProjectSyncSettingsModel(Base):
    """Feature 033 — per-project opt-in auto-move on issue close (default OFF, ADR-0014 §3)."""

    __tablename__ = "project_sync_settings"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("projects.id"), nullable=False
    )
    auto_move_on_issue_close: Mapped[bool] = mapped_column(nullable=False, server_default="false", default=False)
    target_column_id: Mapped[uuid.UUID | None] = mapped_column(PGUUID(as_uuid=True), nullable=True)
    updated_by: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        nullable=False, server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (UniqueConstraint("project_id", name="uq_project_sync_settings_project_id"),)
