from typing import Protocol


class NotificationPort(Protocol):
    def send_email(self, to: str, subject: str, body: str) -> bool:
        """Send an email. Return True on success, False on failure. Never raises."""
        ...
