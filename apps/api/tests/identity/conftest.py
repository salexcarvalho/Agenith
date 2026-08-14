from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import fakeredis
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

API_ROOT = Path(__file__).resolve().parents[2]

pytestmark = pytest.mark.skipif(
    "AGENITH_TEST_DATABASE_URL" not in os.environ,
    reason="Requires a disposable PostgreSQL database via AGENITH_TEST_DATABASE_URL",
)


def _run_alembic(args: list[str]) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=API_ROOT,
        env=os.environ.copy(),
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


@pytest.fixture(scope="package", autouse=True)
def _migrated_schema():
    _run_alembic(["upgrade", "head"])
    yield
    _run_alembic(["downgrade", "base"])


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

    # SESSION_COOKIE_SECURE defaults to True (Constitution XI); TestClient must therefore
    # talk to an https:// base_url or the Secure cookie set by /auth/login is correctly
    # dropped by the client on the next request, exactly as a real browser would over plain
    # HTTP. This exercises the actual production cookie path rather than weakening it for tests.
    return TestClient(app, base_url="https://testserver")
