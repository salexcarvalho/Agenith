"""Correlation ID middleware (feature 021, FR-001, FR-002)."""
import structlog
from fastapi import FastAPI
from fastapi.testclient import TestClient

from agenith.main import app
from agenith.observability.correlation import CorrelationIdMiddleware
from tests.observability.conftest import capture_structured_logs


class TestCorrelation:
    def test_generates_correlation_id_when_absent(self):
        client = TestClient(app, base_url="https://testserver")
        resp = client.get("/health/live")
        assert resp.status_code == 200
        assert resp.headers.get("X-Request-ID")

    def test_adopts_incoming_x_request_id_and_echoes_it(self):
        client = TestClient(app, base_url="https://testserver")
        resp = client.get("/health/live", headers={"X-Request-ID": "test-correlation-abc"})
        assert resp.headers["X-Request-ID"] == "test-correlation-abc"

    def test_two_requests_get_different_generated_ids(self):
        client = TestClient(app, base_url="https://testserver")
        first = client.get("/health/live").headers["X-Request-ID"]
        second = client.get("/health/live").headers["X-Request-ID"]
        assert first != second

    def test_structured_log_line_carries_the_correlation_id_with_zero_external_listener(self):
        """FR-001/FR-002, User Story 1 scenario 2 — the log line exists and carries the ID
        regardless of whether anything is listening for it (no mock collector/scraper here). A
        tiny isolated app (same middleware, one logging route) keeps this test about an
        application log line specifically; the middleware's own access line is covered by
        `test_access_log.py`."""
        with capture_structured_logs() as entries:
            test_app = FastAPI()
            test_app.add_middleware(CorrelationIdMiddleware)

            @test_app.get("/log-something")
            def log_something():
                structlog.get_logger().info("observability_test_event")
                return {"ok": True}

            client = TestClient(test_app, base_url="https://testserver")
            resp = client.get("/log-something", headers={"X-Request-ID": "test-log-line-id"})
            assert resp.status_code == 200

            assert any(e.get("request_id") == "test-log-line-id" for e in entries())
