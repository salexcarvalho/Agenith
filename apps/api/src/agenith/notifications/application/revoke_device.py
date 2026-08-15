from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.notifications.domain.entities import DeviceRegistration, DeviceStatus
from agenith.notifications.domain.errors import DeviceRegistrationNotFound
from agenith.notifications.infrastructure.repository import NotificationRepository


def revoke_device(db: DbSession, user_id: uuid.UUID, device_registration_id: uuid.UUID) -> DeviceRegistration:
    """Revokes a device registration (FR-002) — called on sign-out. Raises
    DeviceRegistrationNotFound if the registration doesn't exist or belongs to a different user
    (non-enumeration, mirrors every other user-scoped resource in this codebase)."""
    repo = NotificationRepository(db)
    device = repo.get_device_by_id(device_registration_id)
    if device is None or device.user_id != user_id:
        raise DeviceRegistrationNotFound(str(device_registration_id))
    return repo.set_device_status(device_registration_id, DeviceStatus.REVOKED)
