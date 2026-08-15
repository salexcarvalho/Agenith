"""Streaming invocation tests (feature 011, FR-001 scenario 4, FR-006/T023)."""
import json

import httpx

from tests.ai.conftest import OPENAI_SUCCESS_BODY, setup_eligible_model


class TestInvokeStreaming:
    def test_streaming_returns_normalized_chunks_terminated_by_usage_record_id(self, client, sent_emails, monkeypatch):
        _org, _ws, project = setup_eligible_model(client, sent_emails, "stream-happy")

        def handler(request):
            return httpx.Response(200, json=OPENAI_SUCCESS_BODY)

        monkeypatch.setattr(
            "agenith.ai.domain.gateway.build_http_client",
            lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
        )

        resp = client.post(
            f"/projects/{project['id']}/ai/invoke",
            json={"provider": "openai", "model_id": "gpt-4.1", "messages": [], "stream": True},
        )
        assert resp.status_code == 200
        lines = [line for line in resp.text.split("\n\n") if line.startswith("data: ")]
        chunks = [json.loads(line[len("data: ") :]) for line in lines]

        assert chunks[-1]["done"] is True
        assert "usage_record_id" in chunks[-1]
        assert all(not c["done"] for c in chunks[:-1])

    def test_streaming_produces_exactly_one_usage_record_not_per_chunk(self, client, sent_emails, monkeypatch):
        _org, _ws, project = setup_eligible_model(client, sent_emails, "stream-usage-once")

        def handler(request):
            return httpx.Response(200, json=OPENAI_SUCCESS_BODY)

        monkeypatch.setattr(
            "agenith.ai.domain.gateway.build_http_client",
            lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
        )

        client.post(
            f"/projects/{project['id']}/ai/invoke",
            json={"provider": "openai", "model_id": "gpt-4.1", "messages": [], "stream": True},
        )

        usage = client.get(f"/projects/{project['id']}/ai/usage").json()["records"]
        assert len(usage) == 1
        assert usage[0]["status"] == "success"
