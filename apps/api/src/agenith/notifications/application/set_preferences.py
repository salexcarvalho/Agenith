from __future__ import annotations

import uuid

from sqlalchemy.orm import Session as DbSession

from agenith.notifications.domain.entities import NotificationPreference
from agenith.notifications.domain.errors import CategoryNotConfigurable
from agenith.notifications.domain.templates import SECURITY_SENSITIVE_EVENT_TYPES
from agenith.notifications.infrastructure.repository import NotificationRepository


def set_preference(
    db: DbSession,
    user_id: uuid.UUID,
    category: str,
    email_enabled: bool | None = None,
    push_enabled: bool | None = None,
    project_id: uuid.UUID | None = None,
) -> NotificationPreference:
    if category in SECURITY_SENSITIVE_EVENT_TYPES:
        raise CategoryNotConfigurable(category)

    repo = NotificationRepository(db)
    existing = repo.get_preference(user_id, category, project_id)
    resolved_email = email_enabled if email_enabled is not None else (existing.email_enabled if existing else True)
    resolved_push = push_enabled if push_enabled is not None else (existing.push_enabled if existing else True)
    return repo.set_preference(user_id, category, resolved_email, resolved_push, project_id)


def list_preferences(db: DbSession, user_id: uuid.UUID) -> list[NotificationPreference]:
    return NotificationRepository(db).list_preferences(user_id)


def list_effective_preferences(
    db: DbSession, user_id: uuid.UUID, project_id: uuid.UUID | None
) -> list[NotificationPreference]:
    """Resolution order (data-model.md, FR-011): when `project_id` is given, a Project-scoped row
    takes precedence over the user's category-level default row, per category."""
    rows = NotificationRepository(db).list_preferences(user_id)
    if project_id is None:
        return [p for p in rows if p.project_id is None]

    by_category: dict[str, NotificationPreference] = {}
    for preference in rows:
        if preference.project_id not in (None, project_id):
            continue
        current = by_category.get(preference.category)
        if current is None or (preference.project_id == project_id and current.project_id is None):
            by_category[preference.category] = preference
    return list(by_category.values())
