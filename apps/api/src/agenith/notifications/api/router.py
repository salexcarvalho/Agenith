"""Notification Center API routes (feature 017).

All endpoints require an authenticated session and operate only on the requester's own data
(FR-017) — user-scoped, no Project/Organization scoping needed.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session as DbSession

from agenith.identity.api.dependencies import get_current_session, get_db
from agenith.identity.domain.entities import Session as SessionEntity
from agenith.notifications.application.mark_read import mark_read
from agenith.notifications.application.register_device import register_device
from agenith.notifications.application.revoke_device import revoke_device
from agenith.notifications.application.set_preferences import (
    list_effective_preferences,
    set_preference,
)
from agenith.notifications.domain.entities import (
    DevicePlatform,
    DeviceRegistration,
    Notification,
    NotificationPreference,
)
from agenith.notifications.domain.errors import (
    CategoryNotConfigurable,
    DeviceRegistrationNotFound,
    NotificationNotFound,
)
from agenith.notifications.infrastructure.repository import NotificationRepository

router = APIRouter(tags=["notifications"])


class NotificationResponse(BaseModel):
    id: uuid.UUID
    event_type: str
    content_snapshot: dict
    read: bool
    created_at: datetime


def _notification_response(notification: Notification) -> NotificationResponse:
    return NotificationResponse(
        id=notification.id, event_type=notification.event_type, content_snapshot=notification.content_snapshot,
        read=notification.read, created_at=notification.created_at,
    )


@router.get("/notifications")
def list_notifications_route(
    unread_only: bool = False,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> list[NotificationResponse]:
    repo = NotificationRepository(db)
    return [_notification_response(n) for n in repo.list_notifications(session.user_id, unread_only)]


class MarkReadResponse(BaseModel):
    id: uuid.UUID
    read: bool
    read_at: datetime | None


@router.post("/notifications/{notification_id}/read")
def mark_read_route(
    notification_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> MarkReadResponse:
    try:
        notification = mark_read(db, session.user_id, notification_id)
    except NotificationNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail={"error": {"code": "not_found"}}
        ) from None
    return MarkReadResponse(id=notification.id, read=notification.read, read_at=notification.read_at)


class PreferenceResponse(BaseModel):
    category: str
    email_enabled: bool
    push_enabled: bool
    project_id: uuid.UUID | None


def _preference_response(preference: NotificationPreference) -> PreferenceResponse:
    return PreferenceResponse(
        category=preference.category, email_enabled=preference.email_enabled,
        push_enabled=preference.push_enabled, project_id=preference.project_id,
    )


@router.get("/notifications/preferences")
def list_preferences_route(
    project_id: uuid.UUID | None = None,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> list[PreferenceResponse]:
    return [_preference_response(p) for p in list_effective_preferences(db, session.user_id, project_id)]


class SetPreferenceRequest(BaseModel):
    email_enabled: bool | None = None
    push_enabled: bool | None = None
    project_id: uuid.UUID | None = None


@router.put("/notifications/preferences/{category}")
def set_preference_route(
    category: str,
    body: SetPreferenceRequest,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> PreferenceResponse:
    try:
        preference = set_preference(
            db, session.user_id, category, body.email_enabled, body.push_enabled, body.project_id
        )
    except CategoryNotConfigurable:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail={"error": {"code": "category_not_configurable"}}
        ) from None
    return _preference_response(preference)


class RegisterDeviceRequest(BaseModel):
    platform: Literal["ios", "android"]
    push_token: str = Field(..., min_length=1)


class DeviceResponse(BaseModel):
    id: uuid.UUID
    platform: str
    push_token: str
    status: str
    registered_at: datetime


def _device_response(device: DeviceRegistration) -> DeviceResponse:
    return DeviceResponse(
        id=device.id, platform=device.platform.value, push_token=device.push_token,
        status=device.status.value, registered_at=device.registered_at,
    )


@router.post("/notifications/devices")
def register_device_route(
    body: RegisterDeviceRequest,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> DeviceResponse:
    device = register_device(db, session.user_id, DevicePlatform(body.platform), body.push_token)
    return _device_response(device)


class RevokeDeviceResponse(BaseModel):
    id: uuid.UUID
    status: str
    revoked_at: datetime | None


@router.delete("/notifications/devices/{device_registration_id}")
def revoke_device_route(
    device_registration_id: uuid.UUID,
    session: SessionEntity = Depends(get_current_session),
    db: DbSession = Depends(get_db),
) -> RevokeDeviceResponse:
    try:
        device = revoke_device(db, session.user_id, device_registration_id)
    except DeviceRegistrationNotFound:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail={"error": {"code": "not_found"}}
        ) from None
    return RevokeDeviceResponse(id=device.id, status=device.status.value, revoked_at=device.revoked_at)
