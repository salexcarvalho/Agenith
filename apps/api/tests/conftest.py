import os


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
