import os
import subprocess
import sys
from pathlib import Path

import pytest

API_ROOT = Path(__file__).resolve().parents[1]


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

    downgrade = _run_alembic(["downgrade", "base"], database_url)
    assert downgrade.returncode == 0, downgrade.stderr
