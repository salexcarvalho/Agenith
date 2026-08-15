import os
import subprocess
import sys
from pathlib import Path

import pytest

API_ROOT = Path(__file__).resolve().parents[1]


def pytest_configure(config) -> None:
    """Set required Settings env vars before any `agenith.*` module is imported.

    Test modules import `agenith.main` (directly or via fixtures) at collection time,
    which eagerly constructs Settings/engine singletons — env vars must exist before
    that first import, not just before individual test functions run.
    """
    test_database_url = os.environ.get("AGENITH_TEST_DATABASE_URL")
    if test_database_url:
        os.environ["DATABASE_URL"] = test_database_url
    else:
        os.environ.setdefault(
            "DATABASE_URL", "postgresql+psycopg://unused:unused@localhost/unused"
        )
    os.environ.setdefault("REDIS_URL", "redis://localhost")
    os.environ.setdefault("RUSTFS_ENDPOINT", "http://localhost:9000")
    os.environ.setdefault("RUSTFS_BUCKET", "test")
    os.environ.setdefault("RUSTFS_ACCESS_KEY", "test")
    os.environ.setdefault("RUSTFS_SECRET_KEY", "test")
    os.environ.setdefault("SMTP_HOST", "localhost")
    os.environ.setdefault("SMTP_PORT", "1025")
    os.environ.setdefault("SMTP_FROM", "noreply@agenith.test")
    os.environ.setdefault("AI_CREDENTIAL_ENCRYPTION_KEY", "WMN9QxatbmH1nnSqSeujCQMaXQww4JZwhdscfFgSypE=")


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


def pytest_collection_modifyitems(items) -> None:
    """Run test_migrations.py last.

    That module downgrades the schema to base and back to head mid-run as part of its own
    assertions. Even restored to head afterward, the downgrade/upgrade cycle changes
    column/type OIDs underneath the app-level engine's already-open connections (built once
    at import time in main.py), which breaks psycopg's server-side prepared-statement cache
    for any test that runs after it and reuses those connections
    (`cached plan must not change result type`). Running it last means no other test's
    connections are still alive to be affected by the schema churn.
    """
    migrations_tests = [item for item in items if "test_migrations.py" in str(item.fspath)]
    if not migrations_tests:
        return
    other_tests = [item for item in items if item not in migrations_tests]
    items[:] = other_tests + migrations_tests


@pytest.fixture(scope="session", autouse=True)
def _migrated_schema():
    """Run Alembic upgrade/downgrade exactly once per test session.

    Migrating per-package (as a package-scoped fixture would) triggers repeated
    downgrade/upgrade cycles against the same live connections TestClient's app-level
    engine holds open, which breaks psycopg's server-side prepared-statement cache
    (`cached plan must not change result type`) once column/type OIDs shift underneath
    it. One session-wide migration avoids that entirely.
    """
    if "AGENITH_TEST_DATABASE_URL" not in os.environ:
        yield
        return
    _run_alembic(["upgrade", "head"])
    yield
    _run_alembic(["downgrade", "base"])
