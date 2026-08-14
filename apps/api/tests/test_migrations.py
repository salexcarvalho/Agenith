import os
import subprocess
import sys
from pathlib import Path

import pytest
from sqlalchemy import create_engine, inspect

API_ROOT = Path(__file__).resolve().parents[1]

IDENTITY_TABLES = {
    "users",
    "email_verification_tokens",
    "password_reset_tokens",
    "sessions",
    "auth_audit_events",
    "user_preferences",
}

TENANCY_TABLES = {
    "organizations",
    "workspaces",
    "projects",
    "organization_memberships",
    "project_memberships",
    "workspace_memberships",
    "project_invitations",
    "authorization_audit_events",
}

ALL_TABLES = IDENTITY_TABLES | TENANCY_TABLES


def _run_alembic(args: list[str], database_url: str) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env["DATABASE_URL"] = database_url
    env.setdefault("REDIS_URL", "redis://localhost")
    env.setdefault("RUSTFS_ENDPOINT", "http://localhost:9000")
    env.setdefault("RUSTFS_BUCKET", "test")
    env.setdefault("RUSTFS_ACCESS_KEY", "test")
    env.setdefault("RUSTFS_SECRET_KEY", "test")
    return subprocess.run(
        [sys.executable, "-m", "alembic", *args],
        cwd=API_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


@pytest.mark.skipif(
    "AGENITH_TEST_DATABASE_URL" not in os.environ,
    reason="Requires a disposable PostgreSQL database via AGENITH_TEST_DATABASE_URL",
)
def test_alembic_upgrade_and_downgrade_clean() -> None:
    database_url = os.environ["AGENITH_TEST_DATABASE_URL"]

    upgrade = _run_alembic(["upgrade", "head"], database_url)
    assert upgrade.returncode == 0, upgrade.stderr

    engine = create_engine(database_url)
    try:
        table_names = set(inspect(engine).get_table_names())
        # After upgrade to head, all tables (identity + tenancy) should exist
        assert ALL_TABLES.issubset(table_names)

        # Verify unique indexes exist on membership tables
        inspector = inspect(engine)
        org_membership_indexes = {idx["name"] for idx in inspector.get_indexes("organization_memberships")}
        assert "ix_org_membership_org_user" in org_membership_indexes

        project_membership_indexes = {idx["name"] for idx in inspector.get_indexes("project_memberships")}
        assert "ix_project_membership_project_user" in project_membership_indexes

        # Verify new 004 indexes exist
        workspace_membership_indexes = {idx["name"] for idx in inspector.get_indexes("workspace_memberships")}
        assert "ix_workspace_membership_workspace_user" in workspace_membership_indexes

        project_invitations_indexes = {idx["name"] for idx in inspector.get_indexes("project_invitations")}
        assert "ix_project_invitations_pending" in project_invitations_indexes

        # Verify new role enum columns exist on project_memberships
        project_columns = {col["name"] for col in inspector.get_columns("project_memberships")}
        assert "role" in project_columns
        assert "approver" in project_columns

        # Verify user_preferences table exists with correct columns (feature 005)
        user_pref_columns = {col["name"] for col in inspector.get_columns("user_preferences")}
        assert "id" in user_pref_columns
        assert "user_id" in user_pref_columns
        assert "locale" in user_pref_columns
        assert "theme" in user_pref_columns
        assert "created_at" in user_pref_columns
        assert "updated_at" in user_pref_columns

        # Verify user_preferences has unique constraint on user_id
        user_pref_constraints = {
            constraint["name"] for constraint in inspector.get_unique_constraints("user_preferences")
        }
        assert "uq_user_preferences_user_id" in user_pref_constraints
    finally:
        engine.dispose()

    downgrade = _run_alembic(["downgrade", "base"], database_url)
    assert downgrade.returncode == 0, downgrade.stderr

    engine = create_engine(database_url)
    try:
        table_names = set(inspect(engine).get_table_names())
        assert not ALL_TABLES.intersection(table_names)
    finally:
        engine.dispose()

    # Restore schema to head: the test session's other DB-backed tests (registered via the
    # session-scoped `_migrated_schema` fixture in tests/conftest.py, which only runs the
    # upgrade once at session start) rely on the schema staying at head for the remainder of
    # the run — this test must not leave the shared test database torn down for them.
    restore = _run_alembic(["upgrade", "head"], database_url)
    assert restore.returncode == 0, restore.stderr
