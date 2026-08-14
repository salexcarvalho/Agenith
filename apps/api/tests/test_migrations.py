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
}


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
        assert IDENTITY_TABLES.issubset(table_names)
    finally:
        engine.dispose()

    downgrade = _run_alembic(["downgrade", "base"], database_url)
    assert downgrade.returncode == 0, downgrade.stderr

    engine = create_engine(database_url)
    try:
        table_names = set(inspect(engine).get_table_names())
        assert not IDENTITY_TABLES.intersection(table_names)
    finally:
        engine.dispose()
