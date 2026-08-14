"""Shared fixtures for organizations/workspaces/projects/memberships integration tests.

Imported by each package's local conftest.py (pytest fixtures are not importable across
packages without a conftest re-export). Mirrors tests/identity/conftest.py's client-fixture
pattern so integration tests exercise the real FastAPI router layer, not just mocked
application-service unit tests.
"""

from __future__ import annotations

import os

import fakeredis
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

pytestmark = pytest.mark.skipif(
    "AGENITH_TEST_DATABASE_URL" not in os.environ,
    reason="Requires a disposable PostgreSQL database via AGENITH_TEST_DATABASE_URL",
)


@pytest.fixture()
def db_engine():
    engine = create_engine(os.environ["DATABASE_URL"])
    yield engine
    engine.dispose()


@pytest.fixture(autouse=True)
def _clean_tenancy_tables(db_engine):
    yield
    with db_engine.begin() as conn:
        for table in (
            "project_invitations",
            "authorization_audit_events",
            "project_memberships",
            "workspace_memberships",
            "organization_memberships",
            "projects",
            "workspaces",
            "organizations",
            "auth_audit_events",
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

    return TestClient(app, base_url="https://testserver")


def register_and_login(client: TestClient, sent_emails: list[dict], email: str) -> TestClient:
    """Register + verify + log in a fresh user; the client keeps the session cookie."""
    client.post("/auth/register", json={"email": email, "password": "Str0ng!Pass"})
    token = sent_emails[-1]["body"].rsplit(": ", 1)[-1].strip()
    client.post("/auth/verify-email", json={"token": token})
    sent_emails.clear()
    client.post("/auth/login", json={"email": email, "password": "Str0ng!Pass"})
    return client


def new_client_for(client: TestClient, sent_emails: list[dict], email: str) -> TestClient:
    """Create a second, independently-authenticated TestClient sharing the same app/DB."""
    other = TestClient(client.app, base_url=client.base_url)
    return register_and_login(other, sent_emails, email)


def user_id_of(client: TestClient):
    """Resolve the UUID of the currently-logged-in user for a TestClient session cookie."""
    import uuid

    from agenith.identity.api import dependencies as deps_module
    from agenith.identity.infrastructure.repository import SessionRepository

    session_id = client.cookies.get("agenith_session")
    db = deps_module._session_factory()
    try:
        session = SessionRepository(db).get_by_id(uuid.UUID(session_id))
        return session.user_id
    finally:
        db.close()


def seed_organization_membership(user_id, organization_id, role: str) -> None:
    """Directly persist an OrganizationMembership, bypassing the API (test setup only)."""
    import uuid

    from agenith.identity.api import dependencies as deps_module
    from agenith.memberships.domain.entities import OrganizationRole
    from agenith.memberships.infrastructure.repository import MembershipRepository

    db = deps_module._session_factory()
    try:
        MembershipRepository(db).create_organization_membership(
            id=uuid.uuid4(),
            organization_id=uuid.UUID(str(organization_id)),
            user_id=uuid.UUID(str(user_id)),
            role=OrganizationRole(role),
            created_at=None,
        )
        db.commit()
    finally:
        db.close()


def seed_workspace_membership(user_id, workspace_id, role: str) -> None:
    """Directly persist a WorkspaceMembership, bypassing the API (test setup only)."""
    import uuid

    from agenith.identity.api import dependencies as deps_module
    from agenith.memberships.domain.entities import WorkspaceRole
    from agenith.memberships.infrastructure.repository import MembershipRepository

    db = deps_module._session_factory()
    try:
        MembershipRepository(db).create_workspace_membership(
            id=uuid.uuid4(),
            workspace_id=uuid.UUID(str(workspace_id)),
            user_id=uuid.UUID(str(user_id)),
            role=WorkspaceRole(role),
            created_at=None,
        )
        db.commit()
    finally:
        db.close()


def seed_project_membership(user_id, project_id, role: str, approver: bool = False) -> None:
    """Directly persist a ProjectMembership, bypassing the API (test setup only)."""
    import uuid
    from datetime import UTC, datetime

    from agenith.identity.api import dependencies as deps_module
    from agenith.memberships.domain.entities import ProjectRole
    from agenith.memberships.infrastructure.repository import MembershipRepository

    db = deps_module._session_factory()
    try:
        MembershipRepository(db).create_project_membership(
            id=uuid.uuid4(),
            project_id=uuid.UUID(str(project_id)),
            user_id=uuid.UUID(str(user_id)),
            role=ProjectRole(role),
            approver=approver,
            created_at=datetime.now(UTC),
        )
        db.commit()
    finally:
        db.close()
