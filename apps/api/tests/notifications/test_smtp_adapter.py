import smtplib
from unittest.mock import MagicMock, patch

from agenith.config import Settings
from agenith.notifications.smtp_adapter import SmtpNotificationAdapter


def _settings() -> Settings:
    return Settings(
        DATABASE_URL="postgresql+psycopg://test:test@localhost/test",
        REDIS_URL="redis://localhost",
        RUSTFS_ENDPOINT="http://localhost:9000",
        RUSTFS_BUCKET="test",
        RUSTFS_ACCESS_KEY="test",
        RUSTFS_SECRET_KEY="test",
        SMTP_HOST="localhost",
        SMTP_PORT=1025,
        SMTP_FROM="noreply@agenith.test",
        SMTP_USE_TLS=False,
    )


@patch("agenith.notifications.smtp_adapter.smtplib.SMTP")
def test_send_email_success(mock_smtp: MagicMock) -> None:
    mock_client = MagicMock()
    mock_smtp.return_value.__enter__.return_value = mock_client

    adapter = SmtpNotificationAdapter(_settings())
    result = adapter.send_email("user@example.com", "Subject", "Body")

    assert result is True
    mock_client.send_message.assert_called_once()


@patch("agenith.notifications.smtp_adapter.smtplib.SMTP")
def test_send_email_failure_returns_false_without_raising(mock_smtp: MagicMock) -> None:
    mock_smtp.return_value.__enter__.side_effect = smtplib.SMTPConnectError(421, "down")

    adapter = SmtpNotificationAdapter(_settings())
    result = adapter.send_email("user@example.com", "Subject", "Body")

    assert result is False
