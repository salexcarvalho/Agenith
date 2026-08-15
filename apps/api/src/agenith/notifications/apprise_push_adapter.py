"""Apprise-based `PushNotificationPort` adapter (feature 020, FR-005/FR-005a).

FCM is the single delivery path for both Android and iOS (Clarifications, research.md Decision 1)
— Firebase delivers to iOS via its own APNs-backed SDK internally, so no separate APNs integration
lives here or anywhere else in this codebase (FR-004, SC-001: this file is the ONLY place any
FCM/APNs-specific symbol may appear).

Apprise's own `notify()` call returns only a bool, with no structured per-target error surfaced to
callers — the underlying HTTP status is only visible through Apprise's logger. Since FR-008 needs
to distinguish an invalid/expired token from a transient failure, this adapter captures Apprise's
log output for the FCM 404 signal ("the token could not be registered" per apprise's own
FCM_HTTP_ERROR_MAP) during the call. This heuristic is exactly the kind of vendor detail
`PushNotificationPort` (FR-004a) exists to isolate — a future adapter replacement can refine or
replace this detection without any calling code changing.
"""
from __future__ import annotations

import logging

import apprise

from agenith.config import Settings
from agenith.notifications.push_port import PushSendResult

_INVALID_TOKEN_MARKERS = ("error=404", "could not be registered")


class _CaptureHandler(logging.Handler):
    def __init__(self) -> None:
        super().__init__()
        self.messages: list[str] = []

    def emit(self, record: logging.LogRecord) -> None:
        self.messages.append(record.getMessage())


class AppriseNotificationAdapter:
    def __init__(self, settings: Settings) -> None:
        self._push_url_template = settings.APPRISE_PUSH_URL

    def send_push(self, push_token: str, title: str, body: str, deep_link: dict) -> PushSendResult:
        if not self._push_url_template:
            return PushSendResult.FAILED

        url = self._push_url_template.format(token=push_token)

        handler = _CaptureHandler()
        apprise_logger = logging.getLogger("apprise")
        apprise_logger.addHandler(handler)
        try:
            client = apprise.Apprise()
            if not client.add(url):
                return PushSendResult.FAILED
            sent = client.notify(title=title, body=body)
        except Exception:  # noqa: BLE001 — PushNotificationPort's contract is "never raises"
            return PushSendResult.FAILED
        finally:
            apprise_logger.removeHandler(handler)

        if sent:
            return PushSendResult.SENT

        combined_log = " ".join(handler.messages).lower()
        if any(marker in combined_log for marker in _INVALID_TOKEN_MARKERS):
            return PushSendResult.INVALID_TOKEN
        return PushSendResult.FAILED
