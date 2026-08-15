"""Core services function identically with the `observability` Compose profile never enabled
(feature 021, FR-006 condition 1, SC-001) — this test IS that condition: no OTel Collector,
Prometheus, or Grafana process exists anywhere in this test run."""


class TestCoreIndependence:
    def test_health_live_unaffected(self, client, sent_emails):
        resp = client.get("/health/live")
        assert resp.status_code == 200
        assert resp.json() == {"status": "ok"}

    def test_health_ready_unaffected(self, client, sent_emails):
        resp = client.get("/health/ready")
        assert resp.status_code in (200, 503)  # depends on this env's DB/Redis/storage reachability
        assert "checks" in resp.json()

    def test_a_normal_authenticated_flow_still_works(self, client, sent_emails):
        resp = client.post("/auth/register", json={"email": "obs-core-a@example.com", "password": "Str0ng!Pass"})
        assert resp.status_code == 201, resp.text
