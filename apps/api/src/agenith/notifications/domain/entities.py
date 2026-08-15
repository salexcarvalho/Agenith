"""Framework-free domain dataclasses for Notification Center & Email (feature 017,
Constitution VII).
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class DeliveryChannel(str, Enum):
    EMAIL = "email"
    PUSH = "push"


class DeliveryStatus(str, Enum):
    SENT = "sent"
    FAILED = "failed"
    SKIPPED_BY_PREFERENCE = "skipped_by_preference"


class DevicePlatform(str, Enum):
    IOS = "ios"
    ANDROID = "android"


class DeviceStatus(str, Enum):
    ACTIVE = "active"
    REVOKED = "revoked"
    INVALID = "invalid"


@dataclass(frozen=True)
class Notification:
    id: uuid.UUID
    recipient_user_id: uuid.UUID
    event_type: str
    content_snapshot: dict
    read: bool
    read_at: datetime | None
    created_at: datetime


@dataclass(frozen=True)
class NotificationDelivery:
    id: uuid.UUID
    notification_id: uuid.UUID
    channel: DeliveryChannel
    status: DeliveryStatus
    attempted_at: datetime
    failure_reason: str | None
    device_registration_id: uuid.UUID | None = None


@dataclass(frozen=True)
class NotificationPreference:
    id: uuid.UUID
    user_id: uuid.UUID
    category: str
    email_enabled: bool
    push_enabled: bool
    project_id: uuid.UUID | None
    updated_at: datetime


@dataclass(frozen=True)
class DeviceRegistration:
    id: uuid.UUID
    user_id: uuid.UUID
    platform: DevicePlatform
    push_token: str
    status: DeviceStatus
    registered_at: datetime
    revoked_at: datetime | None
