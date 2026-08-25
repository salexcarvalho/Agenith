"""Correlation/request ID middleware (feature 021, FR-002/FR-010, research.md Decision 3).

Binds a per-request correlation ID into `structlog.contextvars` — the SAME mechanism
`logging.py`'s `shared_processors` already merges first (001, unchanged) — so every structured
log line emitted while handling a request carries it, with zero coupling to whether OpenTelemetry
or the optional `observability` Compose profile is active (FR-001/FR-002 are core, not optional).
"""
from __future__ import annotations

import time
import uuid
from collections.abc import Iterator
from contextlib import contextmanager

import structlog
from opentelemetry import trace
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response
from starlette.types import ASGIApp

REQUEST_ID_HEADER = "X-Request-ID"


def new_correlation_id() -> str:
    """Generates a fresh correlation ID for work with no originating inbound request (FR-010,
    e.g. a periodic/scheduled job) — every unit of work has exactly one correlation identifier,
    whether inherited from a request or self-generated here."""
    return str(uuid.uuid4())


@contextmanager
def execution_context(**identifiers: str) -> Iterator[None]:
    """Binds one or more execution/correlation identifiers (e.g. `run_id`, `integration_call_id`)
    into structlog context for the duration of the block (FR-008) — AgentRun (012) and external
    integration (016) call sites use this so every log line their code emits during that unit of
    work carries the identifier, ADDITIVE to any inbound request's `request_id` already bound by
    `CorrelationIdMiddleware` (structlog's `bind_contextvars` merges, never replaces wholesale).
    These identifiers are deliberately never redacted (data-model.md: the OPPOSITE of a secret).
    Emits one log line and sets a span attribute per identifier immediately, so the identifier is
    guaranteed to appear in telemetry even if the wrapped code itself never logs anything (FR-008
    does not require the wrapped business logic to be instrumented, only that the identifier
    surfaces in the resulting telemetry).
    """
    span = trace.get_current_span()
    for key, value in identifiers.items():
        span.set_attribute(key, value)
    try:
        structlog.get_logger().info("execution_context_started", **identifiers)
    except Exception:  # noqa: BLE001, S110 — telemetry emission must never break the wrapped business logic
        pass

    tokens = structlog.contextvars.bind_contextvars(**identifiers)
    try:
        yield
    finally:
        structlog.contextvars.reset_contextvars(**tokens)


JOB_PAYLOAD_CORRELATION_KEY = "correlation_id"


def current_correlation_id() -> str | None:
    """Reads the correlation ID already bound for the current request/context, if any."""
    return structlog.contextvars.get_contextvars().get("request_id")


def with_job_correlation(payload: dict) -> dict:
    """Contract: "when the API enqueues a job for asynchronous worker processing, the job payload
    MUST include the originating request's correlation ID as a field" (FR-010,
    contracts/observability-contracts.md). Called at the API's job-enqueue call site; falls back
    to a fresh ID if there is no bound request context (matches FR-010's "self-generated" rule for
    non-request-originated enqueue paths)."""
    return {**payload, JOB_PAYLOAD_CORRELATION_KEY: current_correlation_id() or new_correlation_id()}


@contextmanager
def bind_job_correlation(payload: dict) -> Iterator[None]:
    """Worker-side counterpart of `with_job_correlation` — binds the payload's correlation ID
    into the worker's own structlog context for the duration of processing that job (FR-010)."""
    correlation_id = payload.get(JOB_PAYLOAD_CORRELATION_KEY) or new_correlation_id()
    with execution_context(request_id=correlation_id):
        yield


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    def __init__(self, app: ASGIApp) -> None:
        super().__init__(app)

    async def dispatch(self, request: Request, call_next):
        correlation_id = request.headers.get(REQUEST_ID_HEADER) or new_correlation_id()

        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=correlation_id)
        started = time.perf_counter()
        status_code: int | None = None
        try:
            response: Response = await call_next(request)
            status_code = response.status_code
        finally:
            # The access line is emitted here, through structlog, and never by uvicorn (which is
            # started with `--no-access-log`). Uvicorn's access logger bypasses `logging.py`'s
            # processor chain entirely: it carried no correlation id, stayed plain text even in
            # production (FR-001), and — the reason this matters most — skipped
            # `redact_log_event`. It logged the whole request line including the query string,
            # which put e-mail addresses from `GET .../invitations/lookup?email=…` into the log
            # stream in the clear. Only the path is logged here; query values never are.
            # Resolved per call, not once at import: `cache_logger_on_first_use` binds a
            # module-level logger to whatever configuration was active the first time it
            # was used, which would pin it to a test's capture buffer for the rest of the
            # session.
            structlog.get_logger("agenith.access").info(
                "http_request",
                method=request.method,
                path=request.url.path,
                status_code=status_code,
                duration_ms=round((time.perf_counter() - started) * 1000, 2),
            )
            structlog.contextvars.clear_contextvars()

        response.headers[REQUEST_ID_HEADER] = correlation_id
        return response
