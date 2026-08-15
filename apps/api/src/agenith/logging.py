import logging
import sys

import structlog

from agenith.observability.redaction import redact_log_event


def configure_logging(env: str) -> None:
    shared_processors: list[structlog.types.Processor] = [
        # Already first (001) — feature 021's correlation.py middleware binds `request_id` here via
        # structlog.contextvars.bind_contextvars(), so every log line merges it in automatically.
        # No change needed to this processor chain (research.md Decision 3, FR-001/FR-002).
        structlog.contextvars.merge_contextvars,
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="iso"),
        # feature 021 FR-009/T038: structural redaction — every log line, not just call sites that
        # remember to redact themselves. Runs after context/level/timestamp are merged in so it
        # only ever sees final event-dict keys, never structlog's own internal state.
        redact_log_event,
    ]

    if env == "development":
        renderer: structlog.types.Processor = structlog.dev.ConsoleRenderer()
    else:
        renderer = structlog.processors.JSONRenderer()

    structlog.configure(
        processors=shared_processors + [renderer],
        wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
        logger_factory=structlog.PrintLoggerFactory(file=sys.stdout),
        cache_logger_on_first_use=True,
    )
