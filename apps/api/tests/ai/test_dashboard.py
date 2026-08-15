"""Usage/cost dashboard aggregation tests (feature 011, US4: FR-012/FR-013)."""
import httpx
import pytest

from tests.ai.conftest import OPENAI_SUCCESS_BODY, setup_eligible_model


def _invoke(client, monkeypatch, project):
    def handler(request):
        return httpx.Response(200, json=OPENAI_SUCCESS_BODY)

    monkeypatch.setattr(
        "agenith.ai.domain.gateway.build_http_client",
        lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
    )
    return client.post(
        f"/projects/{project['id']}/ai/invoke",
        json={"provider": "openai", "model_id": "gpt-4.1", "messages": []},
    )


class TestUsageDashboard:
    def test_organization_scope_aggregates_match_underlying_records(self, client, sent_emails, monkeypatch):
        org, _ws, project = setup_eligible_model(client, sent_emails, "dashboard-org")
        client.post(
            f"/organizations/{org['id']}/ai/pricing",
            json={"provider": "openai", "model_id": "gpt-4.1", "input_token_rate": 1.0, "output_token_rate": 1.0},
        )
        _invoke(client, monkeypatch, project)
        _invoke(client, monkeypatch, project)

        dashboard = client.get(f"/organizations/{org['id']}/ai/usage-dashboard").json()
        expected_total = (10 * 1.0 + 5 * 1.0) / 1000.0 * 2
        assert dashboard["total_by_provider"][0]["provider"] == "openai"
        assert dashboard["total_by_provider"][0]["estimated_cost"] == pytest.approx(expected_total, rel=1e-9)
        assert dashboard["total_estimated_cost"] == pytest.approx(expected_total, rel=1e-9)

    def test_project_scope_rolls_up_correctly(self, client, sent_emails, monkeypatch):
        org, _ws, project = setup_eligible_model(client, sent_emails, "dashboard-project")
        _invoke(client, monkeypatch, project)

        dashboard = client.get(
            f"/organizations/{org['id']}/ai/usage-dashboard", params={"scope": "project", "scope_id": project["id"]}
        ).json()
        assert dashboard["total_by_model"][0]["model_id"] == "gpt-4.1"
        assert dashboard["total_by_model"][0]["estimated_cost"] == 0.0
