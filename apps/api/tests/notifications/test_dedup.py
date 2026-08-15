"""FR-013: exactly one Notification per user per event, even when the same event reaches
create_notification more than once via overlapping relevance paths (e.g., a user who is both a
Project member and separately approval-eligible for the same underlying event) — proven directly
against create_notification's real dedup_key mechanism (feature 017, T017).
"""
from agenith.identity.api import dependencies as deps_module
from agenith.notifications.application.create_notification import create_notification
from agenith.notifications.infrastructure.repository import NotificationRepository
from tests.notifications.conftest import setup_project, user_id_of


class TestDedup:
    def test_overlapping_relevance_produces_exactly_one_notification(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "dedup")
        user_id = user_id_of(client)

        db = deps_module._session_factory()
        try:
            settings = deps_module._settings
            shared_dedup_key = f"same-underlying-event:{project['id']}"

            create_notification(
                db, settings, recipient_user_id=user_id, event_type="approval_request_created",
                content_snapshot={"path": "project_member"}, dedup_key=shared_dedup_key,
            )
            create_notification(
                db, settings, recipient_user_id=user_id, event_type="approval_request_created",
                content_snapshot={"path": "approval_eligible"}, dedup_key=shared_dedup_key,
            )

            repo = NotificationRepository(db)
            matching = [
                n for n in repo.list_notifications(user_id) if n.event_type == "approval_request_created"
            ]
            assert len(matching) == 1
        finally:
            db.close()
