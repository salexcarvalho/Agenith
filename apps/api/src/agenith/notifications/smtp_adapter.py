from __future__ import annotations

import smtplib
from email.message import EmailMessage

import structlog

from agenith.config import Settings

logger = structlog.get_logger(__name__)


class SmtpNotificationAdapter:
    def __init__(self, settings: Settings) -> None:
        self._host = settings.SMTP_HOST
        self._port = settings.SMTP_PORT
        self._username = settings.SMTP_USERNAME
        self._password = settings.SMTP_PASSWORD
        self._from_address = settings.SMTP_FROM
        self._use_tls = settings.SMTP_USE_TLS

    def send_email(self, to: str, subject: str, body: str) -> bool:
        message = EmailMessage()
        message["Subject"] = subject
        message["From"] = self._from_address
        message["To"] = to
        message.set_content(body)

        try:
            with smtplib.SMTP(self._host, self._port, timeout=10) as client:
                if self._use_tls:
                    client.starttls()
                if self._username and self._password:
                    client.login(self._username, self._password)
                client.send_message(message)
            return True
        except (smtplib.SMTPException, OSError):
            logger.warning("notification_email_send_failed", to_domain=to.split("@")[-1])
            return False
