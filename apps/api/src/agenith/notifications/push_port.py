"""Push delivery port (feature 020, research.md Decision 3) — a sibling interface to port.py's
`NotificationPort`, not an added method on it, since push has a different shape (title/body/
deep-link/device-token) and failure mode (invalid-token detection, FR-008) than email.
"""
from enum import Enum
from typing import Protocol


class PushSendResult(str, Enum):
    SENT = "sent"
    FAILED = "failed"
    INVALID_TOKEN = "invalid_token"


class PushNotificationPort(Protocol):
    def send_push(self, push_token: str, title: str, body: str, deep_link: dict) -> PushSendResult:
        """Send a push notification to a single device token. Never raises — a delivery or
        provider error must resolve to FAILED (or INVALID_TOKEN, when the failure is specifically
        attributable to a dead/expired token, FR-008), never propagate an exception."""
        ...
