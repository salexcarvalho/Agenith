import io
import json
from contextlib import contextmanager

import structlog

from tests.tenancy_conftest_shared import (  # noqa: F401
    _clean_tenancy_tables,
    client,
    db_engine,
    new_client_for,
    register_and_login,
    seed_project_membership,
    sent_emails,
    sent_pushes,
    user_id_of,
)


@contextmanager
def capture_structured_logs():
    """Configures structlog to render JSON into an in-memory buffer for the duration of the
    block, then ALWAYS restores the suite's normal ("development" console) configuration on exit
    — bound to the real `sys.stdout`, never to pytest's per-test `capsys` capture object (which
    closes the moment the test function returns and would leave a stale, crash-prone reference
    behind for any other test in the session, since structlog's `cache_logger_on_first_use`
    caches the bound logger globally, not per-test).

    Yields a callable returning the list of JSON log entries captured so far.
    """
    from agenith.logging import configure_logging
    from agenith.observability.redaction import redact_log_event

    buffer = io.StringIO()
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            redact_log_event,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(20),  # INFO
        logger_factory=structlog.PrintLoggerFactory(file=buffer),
        cache_logger_on_first_use=True,
    )
    try:

        def entries() -> list[dict]:
            return [json.loads(line) for line in buffer.getvalue().splitlines() if line.strip()]

        yield entries
    finally:
        configure_logging("development")


def setup_project(test_client, test_sent_emails, suffix: str):
    """Register+login the primary client, create Org/Workspace/Project (creator=PROJECT_MANAGER)."""
    register_and_login(test_client, test_sent_emails, f"obs-{suffix}@example.com")
    org = test_client.post("/organizations", json={"name": f"ObsCo-{suffix}"}).json()
    ws = test_client.post("/workspaces", json={"organization_id": org["id"], "name": "WS"}).json()
    project = test_client.post(
        "/projects", json={"workspace_id": ws["id"], "name": "P1", "visibility": "WORKSPACE"}
    ).json()
    return org, ws, project
