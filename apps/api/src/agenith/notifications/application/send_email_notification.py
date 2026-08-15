"""Attempts email delivery for a Notification (feature 017, FR-004-FR-012).

Security-sensitive event types bypass the preference lookup entirely — no code path here can
reach `NotificationRepository.get_preference` for them (FR-011's structural enforcement, data-
model.md's note: "no row means always send, and no code path allows disabling these in the first
place"). Category == event_type in this feature's scope (spec.md never defines a distinct
categorization layer beyond event_type).
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.config import Settings
from agenith.identity.infrastructure.repository import UserRepository
from agenith.notifications.domain.entities import (
    DeliveryChannel,
    DeliveryStatus,
    NotificationDelivery,
)
from agenith.notifications.domain.templates import SECURITY_SENSITIVE_EVENT_TYPES, render
from agenith.notifications.infrastructure.repository import NotificationRepository
from agenith.notifications.smtp_adapter import SmtpNotificationAdapter


def send_email_notification(
    db: DbSession,
    settings: Settings,
    notification_id: uuid.UUID,
    recipient_user_id: uuid.UUID,
    event_type: str,
    language: str,
    template_context: dict,
) -> NotificationDelivery:
    repo = NotificationRepository(db)

    if event_type not in SECURITY_SENSITIVE_EVENT_TYPES:
        preference = repo.get_preference(recipient_user_id, event_type)
        if preference is not None and not preference.email_enabled:
            return repo.create_delivery(
                notification_id, DeliveryChannel.EMAIL, DeliveryStatus.SKIPPED_BY_PREFERENCE, failure_reason=None
            )

    user = UserRepository(db).get_by_id(recipient_user_id)
    if user is None:
        return repo.create_delivery(
            notification_id, DeliveryChannel.EMAIL, DeliveryStatus.FAILED, failure_reason="recipient_not_found"
        )

    subject, body = render(event_type, language, template_context)
    sent = SmtpNotificationAdapter(settings).send_email(to=user.email, subject=subject, body=body)

    if sent:
        return repo.create_delivery(notification_id, DeliveryChannel.EMAIL, DeliveryStatus.SENT, failure_reason=None)
    return repo.create_delivery(
        notification_id, DeliveryChannel.EMAIL, DeliveryStatus.FAILED, failure_reason="smtp_send_failed"
    )
