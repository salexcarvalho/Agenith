"""Integration tests for POST /projects/{project_id}/ai/invoke (feature 011, US1: FR-001-FR-005)."""
import httpx

from tests.ai.conftest import OPENAI_SUCCESS_BODY, setup_eligible_model, setup_project


class TestInvokeEligibleModel:
    def test_invoke_eligible_model_returns_normalized_response(self, client, sent_emails, monkeypatch):
        _org, _ws, project = setup_eligible_model(client, sent_emails, "invoke-happy")

        def handler(request):
            return httpx.Response(200, json=OPENAI_SUCCESS_BODY)

        monkeypatch.setattr(
            "agenith.ai.domain.gateway.build_http_client",
            lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
        )

        resp = client.post(
            f"/projects/{project['id']}/ai/invoke",
            json={"provider": "openai", "model_id": "gpt-4.1", "messages": [{"role": "user", "content": "hi"}]},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["content"] == "hello world"
        assert body["input_tokens"] == 10
        assert body["output_tokens"] == 5
        assert "usage_record_id" in body


class TestInvokeIneligibleModel:
    def test_ineligible_model_rejected_before_any_provider_call(self, client, sent_emails, monkeypatch):
        _org, _ws, project = setup_project(client, sent_emails, "invoke-ineligible")

        def handler(request):
            raise AssertionError("provider must never be called for an ineligible model")

        monkeypatch.setattr(
            "agenith.ai.domain.gateway.build_http_client",
            lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
        )

        resp = client.post(
            f"/projects/{project['id']}/ai/invoke",
            json={"provider": "openai", "model_id": "gpt-4.1", "messages": []},
        )
        assert resp.status_code == 403
        assert resp.json()["detail"]["error"]["code"] == "model_not_eligible"

        usage = client.get(f"/projects/{project['id']}/ai/usage").json()["records"]
        assert usage == []


class TestInvokeProviderFailure:
    def test_bounded_retry_then_normalized_502(self, client, sent_emails, monkeypatch):
        _org, _ws, project = setup_eligible_model(client, sent_emails, "invoke-failure")

        def handler(request):
            return httpx.Response(500, json={"error": "boom"})

        monkeypatch.setattr(
            "agenith.ai.domain.gateway.build_http_client",
            lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
        )

        resp = client.post(
            f"/projects/{project['id']}/ai/invoke",
            json={"provider": "openai", "model_id": "gpt-4.1", "messages": []},
        )
        assert resp.status_code == 502
        assert resp.json()["detail"]["error"]["code"] == "provider_call_failed"

        usage = client.get(f"/projects/{project['id']}/ai/usage").json()["records"]
        assert len(usage) == 1
        assert usage[0]["status"] == "failure"
