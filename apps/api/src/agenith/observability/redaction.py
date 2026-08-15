"""Shared redaction helpers (feature 021, FR-009) — credentials, tokens, full auth headers, and
Project content (body/text fields) must never appear in telemetry; only opaque ID references may.
AgentRun/integration execution IDs (012/016) are the deliberate OPPOSITE of this rule (FR-008) —
they are non-sensitive correlation keys and are never redacted.

Used by both `otel_setup.py`'s span-attribute processor and any log-adjacent code that touches
sensitive values directly (e.g. exception handling around credential/token/content operations).
"""
from __future__ import annotations

from collections.abc import Mapping, MutableMapping
from typing import Any

from opentelemetry.sdk.trace import SpanProcessor

REDACTED = "***redacted***"

# Header names whose values must never appear verbatim in telemetry (OBSERVABILITY.md "full auth
# headers"). Matched case-insensitively.
_SENSITIVE_HEADER_NAMES = frozenset({
    "authorization",
    "cookie",
    "set-cookie",
    "x-csrf-token",
})

# Dict/attribute key fragments that indicate a credential, token, or Project-content body field.
# Substring match (case-insensitive) — deliberately broad, since a false-positive redaction is a
# usability cost while a false-negative is a security incident (Constitution XI).
_SENSITIVE_KEY_FRAGMENTS = (
    "password",
    "secret",
    "token",
    "credential",
    "api_key",
    "apikey",
    "push_token",
    "body",
    "description",
    "content",
    "rationale",
)

# Keys that are exempt from the "content" fragment match above because they are opaque IDs, not
# body text, even though their name contains a matched fragment (e.g. "content_type").
_ALLOWED_EXACT_KEYS = frozenset({
    "content_type", "entity_id", "device_registration_id", "notification_id", "credential_id",
    "run_id", "integration_call_id", "request_id", "correlation_id", "job_correlation_id",
})


def is_sensitive_header(name: str) -> bool:
    return name.lower() in _SENSITIVE_HEADER_NAMES


def is_sensitive_key(key: str) -> bool:
    if key in _ALLOWED_EXACT_KEYS:
        return False
    lowered = key.lower()
    return any(fragment in lowered for fragment in _SENSITIVE_KEY_FRAGMENTS)


def redact_headers(headers: dict[str, str]) -> dict[str, str]:
    return {name: (REDACTED if is_sensitive_header(name) else value) for name, value in headers.items()}


def redact_attributes(attributes: dict[str, object]) -> dict[str, object]:
    """Redacts a flat dict of span/log attributes in place-safe (returns a new dict) fashion —
    used as the last step before attributes are attached to a span or log event."""
    return {key: (REDACTED if is_sensitive_key(key) else value) for key, value in attributes.items()}


def redact_log_event(logger: Any, method_name: str, event_dict: MutableMapping[str, Any]) -> Mapping[str, Any]:
    """`structlog` processor form of `redact_attributes` (FR-009, T038) — wired into
    `logging.py`'s `shared_processors` so EVERY log line is redacted structurally, not only when
    a call site remembers to call `redact_attributes` itself. `event`/`level`/`timestamp` are
    structlog's own reserved keys, never redacted (they are never secrets)."""
    reserved = {"event", "level", "timestamp"}
    return {
        key: (REDACTED if key not in reserved and is_sensitive_key(key) else value)
        for key, value in event_dict.items()
    }


class RedactingSpanProcessor(SpanProcessor):
    """OTel `SpanProcessor` form of `redact_attributes` (FR-009, T038) — wraps a real exporting
    processor, redacting span attributes on end (once all attributes set during the span's
    lifetime are final) before they ever reach the wrapped processor (and therefore any exporter/
    Collector). Subclasses the real SDK `SpanProcessor` base so every other hook the SDK expects
    (`_on_ending`, etc.) has a safe default, delegating only what this class actually needs to
    override.
    """

    def __init__(self, wrapped: SpanProcessor) -> None:
        self._wrapped = wrapped

    def on_start(self, span, parent_context=None) -> None:
        self._wrapped.on_start(span, parent_context)

    def on_end(self, span) -> None:
        if span.attributes:
            redacted = redact_attributes(dict(span.attributes))
            span._attributes = redacted
        self._wrapped.on_end(span)

    def shutdown(self) -> None:
        self._wrapped.shutdown()

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        return self._wrapped.force_flush(timeout_millis)


def sanitize_exception_message(message: str) -> str:
    """A generic, non-parameterized message is always safe — this feature does not attempt to
    scrub secrets out of an arbitrary string (regexing arbitrary exception text for every possible
    secret shape is unreliable, CHK004's actual requirement is that code touching sensitive data
    must not log the raw exception at all). Callers in credential/token/content-adjacent code paths
    must call this INSTEAD of logging `str(exc)` directly."""
    return "An internal error occurred while processing this request."
