from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.notifications.domain.entities import Notification
from agenith.notifications.domain.errors import NotificationNotFound
from agenith.notifications.infrastructure.repository import NotificationRepository


def mark_read(db: DbSession, user_id: uuid.UUID, notification_id: uuid.UUID) -> Notification:
    repo = NotificationRepository(db)
    notification = repo.get_notification_by_id(notification_id)
    if notification is None or notification.recipient_user_id != user_id:
        raise NotificationNotFound(str(notification_id))
    return repo.mark_read(notification_id)
