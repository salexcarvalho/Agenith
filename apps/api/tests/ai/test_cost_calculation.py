"""Cost calculation tests (feature 011, US3: FR-008/FR-009/FR-011)."""
import httpx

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


class TestCostCalculation:
    def test_priced_model_has_numeric_estimated_cost(self, client, sent_emails, monkeypatch):
        org, _ws, project = setup_eligible_model(client, sent_emails, "cost-priced")
        client.post(
            f"/organizations/{org['id']}/ai/pricing",
            json={"provider": "openai", "model_id": "gpt-4.1", "input_token_rate": 1.0, "output_token_rate": 2.0},
        )

        _invoke(client, monkeypatch, project)

        record = client.get(f"/projects/{project['id']}/ai/usage").json()["records"][0]
        assert record["estimated_cost_available"] is True
        assert record["estimated_cost"] == (10 * 1.0 + 5 * 2.0) / 1000.0

    def test_unpriced_model_estimated_cost_is_null_not_zero(self, client, sent_emails, monkeypatch):
        _org, _ws, project = setup_eligible_model(client, sent_emails, "cost-unpriced")

        _invoke(client, monkeypatch, project)

        record = client.get(f"/projects/{project['id']}/ai/usage").json()["records"][0]
        assert record["estimated_cost"] is None
        assert record["estimated_cost_available"] is False

    def test_pricing_change_does_not_alter_existing_record(self, client, sent_emails, monkeypatch):
        org, _ws, project = setup_eligible_model(client, sent_emails, "cost-frozen")
        client.post(
            f"/organizations/{org['id']}/ai/pricing",
            json={"provider": "openai", "model_id": "gpt-4.1", "input_token_rate": 1.0, "output_token_rate": 1.0},
        )

        _invoke(client, monkeypatch, project)
        original_cost = client.get(f"/projects/{project['id']}/ai/usage").json()["records"][0]["estimated_cost"]

        client.post(
            f"/organizations/{org['id']}/ai/pricing",
            json={"provider": "openai", "model_id": "gpt-4.1", "input_token_rate": 100.0, "output_token_rate": 100.0},
        )

        record_after = client.get(f"/projects/{project['id']}/ai/usage").json()["records"][0]
        assert record_after["estimated_cost"] == original_cost
