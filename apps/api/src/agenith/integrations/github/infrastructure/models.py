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
