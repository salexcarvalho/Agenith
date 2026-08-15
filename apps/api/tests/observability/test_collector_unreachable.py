"""An unreachable OTEL_EXPORTER_ENDPOINT must never block a normal request (feature 021, FR-006,
FR-011, CHK001)."""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from agenith.config import get_settings
from agenith.observability.correlation import CorrelationIdMiddleware
from agenith.observability.otel_setup import configure_otel


class TestCollectorUnreachable:
    def test_unreachable_otel_endpoint_does_not_block_or_fail_a_request(self):
        settings = get_settings().model_copy(update={"OTEL_EXPORTER_ENDPOINT": "http://127.0.0.1:1"})

        app = FastAPI()
        app.add_middleware(CorrelationIdMiddleware)
        configure_otel(app, settings, service_name="test-unreachable-collector")

        @app.get("/ping")
        def ping():
            return {"ok": True}

        client = TestClient(app, base_url="https://testserver")
        resp = client.get("/ping")
        assert resp.status_code == 200
        assert resp.json() == {"ok": True}
