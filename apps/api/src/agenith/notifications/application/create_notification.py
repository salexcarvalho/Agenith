"""The single entry point every triggering feature calls (feature 017, research.md Decision 2,
FR-001/FR-007/FR-013).

Always writes the `Notification` row first, unconditionally — a `dedup_key` collision returns the
already-existing notification instead of creating a duplicate (FR-013's exactly-once guarantee,
enforced by a real DB unique constraint, not just an application-layer check). Email delivery is
then attempted and its outcome recorded regardless of success/failure (FR-007) — a failed or
skipped email never affects whether the in-app notification exists.
"""
from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.config import Settings
from agenith.identity.infrastructure.repository import UserPreferenceRepository
from agenith.notifications.application.send_email_notification import send_email_notification
from agenith.notifications.application.send_push_notification import send_push_notification
from agenith.notifications.domain.entities import Notification
from agenith.notifications.domain.templates import render
from agenith.notifications.infrastructure.repository import NotificationRepository


def create_notification(
    db: DbSession,
    settings: Settings,
    recipient_user_id: uuid.UUID,
    event_type: str,
    content_snapshot: dict,
    language: str | None = None,
    dedup_key: str | None = None,
    template_context: dict | None = None,
    project_id: uuid.UUID | None = None,
    deep_link: dict | None = None,
) -> Notification:
    repo = NotificationRepository(db)

    existing = repo.get_by_dedup_key(recipient_user_id, event_type, dedup_key)
    if existing is not None:
        return existing

    notification = repo.create_notification(
        recipient_user_id=recipient_user_id,
        event_type=event_type,
        content_snapshot=content_snapshot,
        dedup_key=dedup_key,
    )

    # FR-005: email content matches the recipient's own language preference unless the caller
    # explicitly overrides it — resolved here (005's UserPreference), never left for each caller
    # to remember to look up.
    resolved_language = language
    if resolved_language is None:
        resolved_language = UserPreferenceRepository(db).get_preferences(recipient_user_id).locale

    send_email_notification(
        db, settings, notification.id, recipient_user_id, event_type, resolved_language, template_context or {}
    )

    # Push alongside (never instead of) email/in-app (020 FR-006) — reuses the same rendered
    # copy as the email's subject/body (title/body), one more independently-tracked channel.
    title, body = render(event_type, resolved_language, template_context or {})
    send_push_notification(
        db, settings, notification.id, recipient_user_id, event_type, project_id, title, body, deep_link
    )

    return notification
