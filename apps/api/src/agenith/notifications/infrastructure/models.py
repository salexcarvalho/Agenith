from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, ForeignKey, Index, UniqueConstraint, func, text
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import Mapped, mapped_column

from agenith.db.base import Base


class NotificationModel(Base):
    __tablename__ = "notifications"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    recipient_user_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False
    )
    event_type: Mapped[str] = mapped_column(nullable=False)
    content_snapshot: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    read_at: Mapped[datetime | None] = mapped_column(nullable=True)
    created_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now())
    # FR-013's dedup key — not part of data-model.md's display columns, purely a structural
    # uniqueness aid so `has_existing_notification` can be a real DB constraint, not just an
    # application-layer convention that could race under concurrent triggers.
    dedup_key: Mapped[str | None] = mapped_column(nullable=True)

    __table_args__ = (
        Index("ix_notifications_recipient_user_id", "recipient_user_id"),
        UniqueConstraint("recipient_user_id", "event_type", "dedup_key", name="uq_notifications_dedup"),
    )


class NotificationDeliveryModel(Base):
    __tablename__ = "notification_deliveries"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    notification_id: Mapped[uuid.UUID] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("notifications.id"), nullable=False
    )
    channel: Mapped[str] = mapped_column(nullable=False)
    status: Mapped[str] = mapped_column(nullable=False)
    attempted_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now())
    failure_reason: Mapped[str | None] = mapped_column(nullable=True)
    # Populated only when channel = push (feature 020, data-model.md fan-out note) — identifies
    # which device a specific push attempt targeted.
    device_registration_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("device_registrations.id"), nullable=True
    )

    __table_args__ = (Index("ix_notification_deliveries_notification_id", "notification_id"),)


class NotificationPreferenceModel(Base):
    __tablename__ = "notification_preferences"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    category: Mapped[str] = mapped_column(nullable=False)
    email_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    push_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    # NULL = user's category-level default; set = Project-scoped override (feature 020, FR-011).
    project_id: Mapped[uuid.UUID | None] = mapped_column(
        PGUUID(as_uuid=True), ForeignKey("projects.id"), nullable=True
    )
    updated_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now(), onupdate=func.now())

    __table_args__ = (
        Index(
            "uq_notification_preferences_default",
            "user_id",
            "category",
            unique=True,
            postgresql_where=text("project_id IS NULL"),
        ),
        Index(
            "uq_notification_preferences_project_scoped",
            "user_id",
            "category",
            "project_id",
            unique=True,
            postgresql_where=text("project_id IS NOT NULL"),
        ),
    )


class DeviceRegistrationModel(Base):
    __tablename__ = "device_registrations"

    id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(PGUUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    platform: Mapped[str] = mapped_column(nullable=False)
    push_token: Mapped[str] = mapped_column(nullable=False)
    status: Mapped[str] = mapped_column(nullable=False, default="active")
    registered_at: Mapped[datetime] = mapped_column(nullable=False, server_default=func.now())
    revoked_at: Mapped[datetime | None] = mapped_column(nullable=True)

    __table_args__ = (
        UniqueConstraint("user_id", "push_token", name="uq_device_registrations_user_token"),
        Index("ix_device_registrations_user_id", "user_id"),
    )
