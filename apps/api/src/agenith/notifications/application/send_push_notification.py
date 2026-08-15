"""Attempts push delivery for a Notification, fanning out to every one of the recipient's active
devices (feature 020, FR-006-FR-009, FR-013, data-model.md fan-out note).

Security-sensitive event types bypass the preference lookup entirely, mirroring
send_email_notification.py's identical rule for email (FR-012).
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.config import Settings
from agenith.memberships.infrastructure.repository import MembershipRepository
from agenith.notifications.apprise_push_adapter import AppriseNotificationAdapter
from agenith.notifications.domain.entities import (
    DeliveryChannel,
    DeliveryStatus,
    DeviceStatus,
    NotificationDelivery,
)
from agenith.notifications.domain.templates import SECURITY_SENSITIVE_EVENT_TYPES
from agenith.notifications.infrastructure.repository import NotificationRepository
from agenith.notifications.push_port import PushNotificationPort, PushSendResult


def send_push_notification(
    db: DbSession,
    settings: Settings,
    notification_id: uuid.UUID,
    recipient_user_id: uuid.UUID,
    event_type: str,
    project_id: uuid.UUID | None,
    title: str,
    body: str,
    deep_link: dict | None,
    push_adapter: PushNotificationPort | None = None,
) -> list[NotificationDelivery]:
    repo = NotificationRepository(db)

    if event_type not in SECURITY_SENSITIVE_EVENT_TYPES:
        preference = repo.get_effective_preference(recipient_user_id, event_type, project_id)
        if preference is not None and not preference.push_enabled:
            return [
                repo.create_delivery(
                    notification_id, DeliveryChannel.PUSH, DeliveryStatus.SKIPPED_BY_PREFERENCE, failure_reason=None
                )
            ]

    # FR-013: access is re-evaluated at send time, not cached from event time — a Project-scoped
    # event only pushes to a recipient who still has legitimate access right now.
    if project_id is not None:
        has_access = MembershipRepository(db).get_project_membership(recipient_user_id, project_id) is not None
        if not has_access:
            return []

    devices = repo.list_active_devices(recipient_user_id)
    if not devices:
        return []

    port = push_adapter or AppriseNotificationAdapter(settings)
    deliveries: list[NotificationDelivery] = []
    for device in devices:
        result = port.send_push(device.push_token, title, body, deep_link or {})

        if result == PushSendResult.SENT:
            status, failure_reason = DeliveryStatus.SENT, None
        elif result == PushSendResult.INVALID_TOKEN:
            status, failure_reason = DeliveryStatus.FAILED, "invalid_token"
            repo.set_device_status(device.id, DeviceStatus.INVALID)
        else:
            status, failure_reason = DeliveryStatus.FAILED, "push_send_failed"

        deliveries.append(
            repo.create_delivery(
                notification_id, DeliveryChannel.PUSH, status, failure_reason, device_registration_id=device.id
            )
        )

    return deliveries
