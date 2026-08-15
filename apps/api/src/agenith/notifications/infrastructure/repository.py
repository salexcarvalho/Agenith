from __future__ import annotations

import uuid
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from agenith.notifications.domain.entities import (
    DeliveryChannel,
    DeliveryStatus,
    DevicePlatform,
    DeviceRegistration,
    DeviceStatus,
    Notification,
    NotificationDelivery,
    NotificationPreference,
)
from agenith.notifications.infrastructure.models import (
    DeviceRegistrationModel,
    NotificationDeliveryModel,
    NotificationModel,
    NotificationPreferenceModel,
)


class NotificationRepository:
    def __init__(self, db: DbSession):
        self.db = db

    # --- Notification ---

    def has_existing_notification(self, user_id: uuid.UUID, event_type: str, dedup_key: str | None) -> bool:
        return self.get_by_dedup_key(user_id, event_type, dedup_key) is not None

    def get_by_dedup_key(
        self, user_id: uuid.UUID, event_type: str, dedup_key: str | None
    ) -> Notification | None:
        if dedup_key is None:
            return None
        model = self.db.execute(
            select(NotificationModel).where(
                NotificationModel.recipient_user_id == user_id,
                NotificationModel.event_type == event_type,
                NotificationModel.dedup_key == dedup_key,
            )
        ).scalar_one_or_none()
        return self._notification_to_entity(model) if model else None

    def create_notification(
        self, recipient_user_id: uuid.UUID, event_type: str, content_snapshot: dict, dedup_key: str | None
    ) -> Notification:
        model = NotificationModel(
            id=uuid.uuid4(),
            recipient_user_id=recipient_user_id,
            event_type=event_type,
            content_snapshot=content_snapshot,
            read=False,
            read_at=None,
            created_at=datetime.now(UTC),
            dedup_key=dedup_key,
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        return self._notification_to_entity(model)

    def get_notification_by_id(self, notification_id: uuid.UUID) -> Notification | None:
        model = self.db.get(NotificationModel, notification_id)
        return self._notification_to_entity(model) if model else None

    def list_notifications(self, user_id: uuid.UUID, unread_only: bool = False) -> list[Notification]:
        query = select(NotificationModel).where(NotificationModel.recipient_user_id == user_id)
        if unread_only:
            query = query.where(NotificationModel.read.is_(False))
        models = self.db.execute(query.order_by(NotificationModel.created_at.desc())).scalars().all()
        return [self._notification_to_entity(m) for m in models]

    def mark_read(self, notification_id: uuid.UUID) -> Notification:
        model = self.db.get(NotificationModel, notification_id)
        assert model is not None
        model.read = True
        model.read_at = datetime.now(UTC)
        self.db.commit()
        self.db.refresh(model)
        return self._notification_to_entity(model)

    # --- Delivery ---

    def create_delivery(
        self,
        notification_id: uuid.UUID,
        channel: DeliveryChannel,
        status: DeliveryStatus,
        failure_reason: str | None,
        device_registration_id: uuid.UUID | None = None,
    ) -> NotificationDelivery:
        model = NotificationDeliveryModel(
            id=uuid.uuid4(),
            notification_id=notification_id,
            channel=channel.value,
            status=status.value,
            attempted_at=datetime.now(UTC),
            failure_reason=failure_reason,
            device_registration_id=device_registration_id,
        )
        self.db.add(model)
        self.db.commit()
        self.db.refresh(model)
        return self._delivery_to_entity(model)

    def list_deliveries(self, notification_id: uuid.UUID) -> list[NotificationDelivery]:
        models = self.db.execute(
            select(NotificationDeliveryModel).where(NotificationDeliveryModel.notification_id == notification_id)
        ).scalars().all()
        return [self._delivery_to_entity(m) for m in models]

    # --- Preferences ---

    def get_preference(
        self, user_id: uuid.UUID, category: str, project_id: uuid.UUID | None = None
    ) -> NotificationPreference | None:
        model = self.db.execute(
            select(NotificationPreferenceModel).where(
                NotificationPreferenceModel.user_id == user_id,
                NotificationPreferenceModel.category == category,
                NotificationPreferenceModel.project_id == project_id,
            )
        ).scalar_one_or_none()
        return self._preference_to_entity(model) if model else None

    def get_effective_preference(
        self, user_id: uuid.UUID, category: str, project_id: uuid.UUID | None
    ) -> NotificationPreference | None:
        """Resolution order (data-model.md, FR-011): a Project-scoped row takes precedence over
        the user's category-level default row; None means no explicit preference exists at all
        (caller applies the safe default)."""
        if project_id is not None:
            scoped = self.get_preference(user_id, category, project_id)
            if scoped is not None:
                return scoped
        return self.get_preference(user_id, category, None)

    def list_preferences(self, user_id: uuid.UUID) -> list[NotificationPreference]:
        models = self.db.execute(
            select(NotificationPreferenceModel).where(NotificationPreferenceModel.user_id == user_id)
        ).scalars().all()
        return [self._preference_to_entity(m) for m in models]

    def set_preference(
        self,
        user_id: uuid.UUID,
        category: str,
        email_enabled: bool,
        push_enabled: bool,
        project_id: uuid.UUID | None = None,
    ) -> NotificationPreference:
        model = self.db.execute(
            select(NotificationPreferenceModel).where(
                NotificationPreferenceModel.user_id == user_id,
                NotificationPreferenceModel.category == category,
                NotificationPreferenceModel.project_id == project_id,
            )
        ).scalar_one_or_none()
        if model is None:
            model = NotificationPreferenceModel(
                id=uuid.uuid4(),
                user_id=user_id,
                category=category,
                email_enabled=email_enabled,
                push_enabled=push_enabled,
                project_id=project_id,
                updated_at=datetime.now(UTC),
            )
            self.db.add(model)
        else:
            model.email_enabled = email_enabled
            model.push_enabled = push_enabled
            model.updated_at = datetime.now(UTC)
        self.db.commit()
        self.db.refresh(model)
        return self._preference_to_entity(model)

    # --- Device registrations ---

    def register_device(
        self, user_id: uuid.UUID, platform: DevicePlatform, push_token: str
    ) -> DeviceRegistration:
        model = self.db.execute(
            select(DeviceRegistrationModel).where(
                DeviceRegistrationModel.user_id == user_id,
                DeviceRegistrationModel.push_token == push_token,
            )
        ).scalar_one_or_none()
        if model is None:
            model = DeviceRegistrationModel(
                id=uuid.uuid4(),
                user_id=user_id,
                platform=platform.value,
                push_token=push_token,
                status=DeviceStatus.ACTIVE.value,
                registered_at=datetime.now(UTC),
                revoked_at=None,
            )
            self.db.add(model)
        else:
            model.platform = platform.value
            model.status = DeviceStatus.ACTIVE.value
            model.revoked_at = None
        self.db.commit()
        self.db.refresh(model)
        return self._device_to_entity(model)

    def get_device_by_id(self, device_registration_id: uuid.UUID) -> DeviceRegistration | None:
        model = self.db.get(DeviceRegistrationModel, device_registration_id)
        return self._device_to_entity(model) if model else None

    def list_active_devices(self, user_id: uuid.UUID) -> list[DeviceRegistration]:
        models = self.db.execute(
            select(DeviceRegistrationModel).where(
                DeviceRegistrationModel.user_id == user_id,
                DeviceRegistrationModel.status == DeviceStatus.ACTIVE.value,
            )
        ).scalars().all()
        return [self._device_to_entity(m) for m in models]

    def set_device_status(self, device_registration_id: uuid.UUID, status: DeviceStatus) -> DeviceRegistration:
        model = self.db.get(DeviceRegistrationModel, device_registration_id)
        assert model is not None
        model.status = status.value
        if status in (DeviceStatus.REVOKED, DeviceStatus.INVALID):
            model.revoked_at = datetime.now(UTC)
        self.db.commit()
        self.db.refresh(model)
        return self._device_to_entity(model)

    # --- Conversion helpers ---

    def _notification_to_entity(self, model: NotificationModel) -> Notification:
        return Notification(
            id=model.id, recipient_user_id=model.recipient_user_id, event_type=model.event_type,
            content_snapshot=model.content_snapshot, read=model.read, read_at=model.read_at,
            created_at=model.created_at,
        )

    def _delivery_to_entity(self, model: NotificationDeliveryModel) -> NotificationDelivery:
        return NotificationDelivery(
            id=model.id, notification_id=model.notification_id, channel=DeliveryChannel(model.channel),
            status=DeliveryStatus(model.status), attempted_at=model.attempted_at,
            failure_reason=model.failure_reason, device_registration_id=model.device_registration_id,
        )

    def _preference_to_entity(self, model: NotificationPreferenceModel) -> NotificationPreference:
        return NotificationPreference(
            id=model.id, user_id=model.user_id, category=model.category, email_enabled=model.email_enabled,
            push_enabled=model.push_enabled, project_id=model.project_id, updated_at=model.updated_at,
        )

    def _device_to_entity(self, model: DeviceRegistrationModel) -> DeviceRegistration:
        return DeviceRegistration(
            id=model.id, user_id=model.user_id, platform=DevicePlatform(model.platform),
            push_token=model.push_token, status=DeviceStatus(model.status),
            registered_at=model.registered_at, revoked_at=model.revoked_at,
        )
