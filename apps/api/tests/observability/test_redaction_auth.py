"""No full auth header/session token value ever appears in telemetry (feature 021, FR-009,
SC-003, OBSERVABILITY.md "full auth headers")."""
from agenith.observability.redaction import is_sensitive_header, redact_headers


class TestRedactionAuth:
    def test_authorization_header_is_redacted(self):
        headers = redact_headers({"Authorization": "Bearer sk-real-token-value", "Content-Type": "application/json"})
        assert headers["Authorization"] == "***redacted***"
        assert headers["Content-Type"] == "application/json"  # not sensitive, preserved

    def test_cookie_header_is_redacted(self):
        headers = redact_headers({"Cookie": "agenith_session=abc123; agenith_csrf=def456"})
        assert headers["Cookie"] == "***redacted***"

    def test_csrf_token_header_is_redacted(self):
        headers = redact_headers({"X-CSRF-Token": "csrf-value-xyz"})
        assert headers["X-CSRF-Token"] == "***redacted***"

    def test_header_matching_is_case_insensitive(self):
        assert is_sensitive_header("authorization")
        assert is_sensitive_header("AUTHORIZATION")
        assert is_sensitive_header("Authorization")
