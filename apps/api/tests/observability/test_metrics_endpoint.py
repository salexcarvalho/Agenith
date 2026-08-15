"""/metrics endpoint (feature 021, FR-003, SC-001, User Story 1 scenario 3)."""
from fastapi.testclient import TestClient

from agenith.main import app


class TestMetricsEndpoint:
    def test_metrics_returns_200_prometheus_format_with_no_collector_reachable(self):
        client = TestClient(app, base_url="https://testserver")
        resp = client.get("/metrics")
        assert resp.status_code == 200
        assert "text/plain" in resp.headers["content-type"]
        assert "agenith_http_requests_total" in resp.text or resp.text == ""  # first-ever call may precede any sample

    def test_metrics_reflects_a_request_that_already_happened(self):
        client = TestClient(app, base_url="https://testserver")
        client.get("/health/live")
        resp = client.get("/metrics")
        assert "agenith_http_requests_total" in resp.text
        assert 'route="/health/live"' in resp.text

    def test_metrics_functions_with_zero_external_scraper_present(self):
        """User Story 1 scenario 3 — the endpoint's own function does not depend on the
        `observability` profile/Prometheus actually scraping it; calling it directly here IS the
        proof, since no scraper process exists in this test environment at all."""
        client = TestClient(app, base_url="https://testserver")
        resp = client.get("/metrics")
        assert resp.status_code == 200
