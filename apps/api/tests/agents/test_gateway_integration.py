"""Integration tests proving a run genuinely invokes 011's gateway (FR-006/FR-009), covering the
real-usage-record-link, no-model-configured, and gateway-failure-marks-run-partial paths.
"""
import httpx

from tests.agents.conftest import enable, setup_project
from tests.ai.conftest import OPENAI_SUCCESS_BODY, VALID_KEYS


def _configure_eligible_model(client, org_id: str, provider: str = "openai", model_id: str = "gpt-4.1") -> None:
    client.post(f"/organizations/{org_id}/ai/providers/{provider}/credential", json={"api_key": VALID_KEYS[provider]})
    entry = client.post(
        f"/organizations/{org_id}/ai/catalog", json={"provider": provider, "model_id": model_id, "capabilities": {}}
    ).json()
    client.patch(f"/organizations/{org_id}/ai/catalog/{entry['id']}", json={"enabled": True})


class TestGatewayIntegration:
    def test_run_links_real_usage_record_when_model_configured(self, client, sent_emails, monkeypatch):
        org, _ws, project = setup_project(client, sent_emails, "gateway-real")
        _configure_eligible_model(client, org["id"])
        enable(client, project["id"])

        def handler(request):
            return httpx.Response(200, json=OPENAI_SUCCESS_BODY)

        monkeypatch.setattr(
            "agenith.ai.domain.gateway.build_http_client",
            lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
        )

        run = client.post(
            f"/projects/{project['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "Analyze this idea"},
        ).json()
        assert run["status"] == "completed"

        fetched = client.get(f"/projects/{project['id']}/agents/runs/{run['id']}").json()
        assert fetched["model_provider"] == "openai"
        assert fetched["model_id"] == "gpt-4.1"
        step = next(s for s in fetched["steps"] if s["kind"] == "gateway_call")
        assert step["status"] == "completed"
        assert step["usage_record_id"] is not None
        artifact = next(a for a in fetched["artifacts"] if a["content"] == "hello world")
        assert artifact["content"] == "hello world"

        usage_records = client.get(f"/projects/{project['id']}/ai/usage").json()["records"]
        assert any(str(r["id"]) == step["usage_record_id"] for r in usage_records)

    def test_run_completes_when_no_model_configured(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "gateway-none")
        enable(client, project["id"])

        run = client.post(
            f"/projects/{project['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "hi"},
        ).json()
        assert run["status"] == "completed"

        fetched = client.get(f"/projects/{project['id']}/agents/runs/{run['id']}").json()
        assert fetched["model_provider"] is None
        assert fetched["model_id"] is None
        step = next(s for s in fetched["steps"] if s["kind"] == "gateway_call")
        assert step["usage_record_id"] is None
        artifact = next(a for a in fetched["artifacts"] if "No model configured" in a["content"])
        assert "No model configured" in artifact["content"]

    def test_run_marked_partial_when_gateway_call_fails(self, client, sent_emails, monkeypatch):
        org, _ws, project = setup_project(client, sent_emails, "gateway-fail")
        _configure_eligible_model(client, org["id"])
        enable(client, project["id"])

        def handler(request):
            return httpx.Response(500, json={"error": "boom"})

        monkeypatch.setattr(
            "agenith.ai.domain.gateway.build_http_client",
            lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
        )

        run = client.post(
            f"/projects/{project['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "hi"},
        ).json()
        assert run["status"] == "partial"

        fetched = client.get(f"/projects/{project['id']}/agents/runs/{run['id']}").json()
        gateway_step = next(s for s in fetched["steps"] if s["kind"] == "gateway_call")
        assert gateway_step["status"] == "failed"
        assert gateway_step["usage_record_id"] is None
