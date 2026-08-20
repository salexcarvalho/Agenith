from __future__ import annotations

import os

import fakeredis
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from tests.files.conftest import (
    fake_storage,  # noqa: F401 — re-exported for tests/identity/test_avatar.py
)

pytestmark = pytest.mark.skipif(
    "AGENITH_TEST_DATABASE_URL" not in os.environ,
    reason="Requires a disposable PostgreSQL database via AGENITH_TEST_DATABASE_URL",
)


@pytest.fixture()
def db_engine():
    engine = create_engine(os.environ["DATABASE_URL"])
    yield engine
    engine.dispose()


@pytest.fixture()
def db_session_factory(db_engine):
    return sessionmaker(bind=db_engine)


@pytest.fixture(autouse=True)
def _clean_tables(db_engine):
    yield
    with db_engine.begin() as conn:
        for table in (
            "notification_deliveries",
            "notifications",
            "notification_preferences",
            "user_preferences",
            "authorization_audit_events",
            "task_attachment_refs",
            "task_github_refs",
            "task_spec_refs",
            "task_dependencies",
            "task_comments",
            "task_checklist_items",
            "task_assignees",
            "task_move_log",
            "tasks",
            "columns",
            "boards",
            "project_invitations",
            "project_memberships",
            "workspace_memberships",
            "organization_memberships",
            "projects",
            "workspaces",
            "organizations",
            "auth_audit_events",
            "user_identities",
            "oidc_states",
            "sessions",
            "password_reset_tokens",
            "email_verification_tokens",
            "users",
        ):
            conn.exec_driver_sql(f"DELETE FROM {table}")


@pytest.fixture()
def sent_emails() -> list[dict]:
    return []


@pytest.fixture()
def client(monkeypatch, sent_emails) -> TestClient:
    from agenith.identity.api import dependencies as deps_module
    from agenith.main import app

    fake_redis = fakeredis.FakeStrictRedis()
    monkeypatch.setattr(deps_module, "_redis_client", fake_redis)

    def _fake_send_email(self, to, subject, body) -> bool:
        sent_emails.append({"to": to, "subject": subject, "body": body})
        return True

    monkeypatch.setattr(
        "agenith.notifications.smtp_adapter.SmtpNotificationAdapter.send_email",
        _fake_send_email,
    )

    # SESSION_COOKIE_SECURE defaults to True (Constitution XI); TestClient must therefore
    # talk to an https:// base_url or the Secure cookie set by /auth/login is correctly
    # dropped by the client on the next request, exactly as a real browser would over plain
    # HTTP. This exercises the actual production cookie path rather than weakening it for tests.
    return TestClient(app, base_url="https://testserver")
