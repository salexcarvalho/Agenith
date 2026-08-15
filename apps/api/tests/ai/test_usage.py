"""Usage-record creation timing tests (feature 011, US2: FR-006/FR-007)."""
import httpx

from tests.ai.conftest import OPENAI_SUCCESS_BODY, setup_eligible_model, setup_project


class TestUsageRecordCreation:
    def test_successful_invocation_creates_exactly_one_record_with_correct_fields(self, client, sent_emails, monkeypatch):
        _org, _ws, project = setup_eligible_model(client, sent_emails, "usage-success")

        def handler(request):
            return httpx.Response(200, json=OPENAI_SUCCESS_BODY)

        monkeypatch.setattr(
            "agenith.ai.domain.gateway.build_http_client",
            lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
        )

        client.post(
            f"/projects/{project['id']}/ai/invoke",
            json={"provider": "openai", "model_id": "gpt-4.1", "messages": []},
        )

        records = client.get(f"/projects/{project['id']}/ai/usage").json()["records"]
        assert len(records) == 1
        record = records[0]
        assert record["provider"] == "openai"
        assert record["model_id"] == "gpt-4.1"
        assert record["input_tokens"] == 10
        assert record["output_tokens"] == 5
        assert record["status"] == "success"
        assert record["latency_ms"] >= 0

    def test_failed_invocation_creates_one_record_with_failure_status(self, client, sent_emails, monkeypatch):
        _org, _ws, project = setup_eligible_model(client, sent_emails, "usage-failure")

        def handler(request):
            return httpx.Response(500, json={})

        monkeypatch.setattr(
            "agenith.ai.domain.gateway.build_http_client",
            lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
        )

        client.post(
            f"/projects/{project['id']}/ai/invoke",
            json={"provider": "openai", "model_id": "gpt-4.1", "messages": []},
        )

        records = client.get(f"/projects/{project['id']}/ai/usage").json()["records"]
        assert len(records) == 1
        assert records[0]["status"] == "failure"

    def test_rejected_pre_dispatch_invocation_creates_zero_records(self, client, sent_emails, monkeypatch):
        _org, _ws, project = setup_project(client, sent_emails, "usage-rejected")

        def handler(request):
            raise AssertionError("must not be called for a pre-dispatch rejection")

        monkeypatch.setattr(
            "agenith.ai.domain.gateway.build_http_client",
            lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
        )

        client.post(
            f"/projects/{project['id']}/ai/invoke",
            json={"provider": "openai", "model_id": "gpt-4.1", "messages": []},
        )

        records = client.get(f"/projects/{project['id']}/ai/usage").json()["records"]
        assert records == []
