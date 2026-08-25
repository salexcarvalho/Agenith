"""Every request emits one structured access line, and it never carries query values.

Before this, the only per-request log line came from uvicorn's own access logger, which bypasses
`agenith.logging`'s processor chain: no correlation id, plain text even in production (FR-001),
and — the reason it mattered — no `redact_log_event`. It logged the whole request line including
the query string, so `GET /projects/{id}/invitations/lookup?email=…` put an e-mail address into
the log stream in the clear.
"""
from fastapi.testclient import TestClient

from agenith.main import app
from tests.observability.conftest import capture_structured_logs


class TestAccessLog:
    def test_every_request_emits_one_structured_access_line(self):
        with capture_structured_logs() as entries:
            client = TestClient(app, base_url="https://testserver")
            response = client.get("/health/live", headers={"X-Request-ID": "access-log-id"})
            assert response.status_code == 200

            access = [e for e in entries() if e.get("event") == "http_request"]
            assert len(access) == 1, access
            assert access[0]["request_id"] == "access-log-id"
            assert access[0]["method"] == "GET"
            assert access[0]["path"] == "/health/live"
            assert access[0]["status_code"] == 200
            assert isinstance(access[0]["duration_ms"], int | float)

    def test_the_query_string_never_reaches_the_log(self):
        """FR-009 — the invitation lookup takes an e-mail as a query parameter."""
        with capture_structured_logs() as entries:
            client = TestClient(app, base_url="https://testserver")
            client.get("/health/live?email=someone@example.com&token=super-secret-value")

            rendered = str(entries())
            assert "someone@example.com" not in rendered
            assert "super-secret-value" not in rendered
            access = [e for e in entries() if e.get("event") == "http_request"]
            assert access and access[0]["path"] == "/health/live"

    def test_a_failing_request_is_still_logged_with_its_status(self):
        with capture_structured_logs() as entries:
            client = TestClient(app, base_url="https://testserver")
            response = client.get("/users/me")
            assert response.status_code == 401

            access = [e for e in entries() if e.get("event") == "http_request"]
            assert access and access[0]["status_code"] == 401
