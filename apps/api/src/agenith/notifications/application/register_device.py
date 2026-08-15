from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.notifications.domain.entities import DevicePlatform, DeviceRegistration
from agenith.notifications.infrastructure.repository import NotificationRepository


def register_device(
    db: DbSession, user_id: uuid.UUID, platform: DevicePlatform, push_token: str
) -> DeviceRegistration:
    """Registers or re-registers a device (FR-001) — idempotent on (user_id, push_token): a prior
    revoked/invalid row for the same token is refreshed to active rather than duplicated
    (spec.md Edge Cases)."""
    return NotificationRepository(db).register_device(user_id, platform, push_token)
