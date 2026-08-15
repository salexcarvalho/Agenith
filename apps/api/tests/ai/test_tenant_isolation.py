from tests.ai.conftest import VALID_KEYS, setup_eligible_model, setup_org
from tests.tenancy_conftest_shared import new_client_for


class TestTenantIsolation:
    def test_non_member_get_providers_returns_404(self, client, sent_emails):
        org = setup_org(client, sent_emails, "isolation")
        outsider = new_client_for(client, sent_emails, "outsider@example.com")

        resp = outsider.get(f"/organizations/{org['id']}/ai/providers")
        assert resp.status_code == 404
        assert resp.json()["detail"]["error"]["code"] == "not_found"

    def test_non_member_configure_returns_404(self, client, sent_emails):
        org = setup_org(client, sent_emails, "isolation-configure")
        outsider = new_client_for(client, sent_emails, "outsider2@example.com")

        resp = outsider.post(
            f"/organizations/{org['id']}/ai/providers/openai/credential",
            json={"api_key": VALID_KEYS["openai"]},
        )
        assert resp.status_code == 404

    def test_non_workspace_member_effective_catalog_404(self, client, sent_emails):
        org = setup_org(client, sent_emails, "isolation-ws")
        ws = client.post("/workspaces", json={"organization_id": org["id"], "name": "WS"}).json()
        outsider = new_client_for(client, sent_emails, "outsider3@example.com")

        resp = outsider.get(f"/workspaces/{ws['id']}/ai/effective-catalog")
        assert resp.status_code == 404


class TestGatewayUsageTenantIsolation:
    """Feature 011 (T024): non-member queries against invoke/usage/dashboard endpoints get 404."""

    def test_non_member_invoke_returns_404(self, client, sent_emails):
        _org, _ws, project = setup_eligible_model(client, sent_emails, "isolation-invoke")
        outsider = new_client_for(client, sent_emails, "outsider-invoke@example.com")

        resp = outsider.post(
            f"/projects/{project['id']}/ai/invoke",
            json={"provider": "openai", "model_id": "gpt-4.1", "messages": []},
        )
        assert resp.status_code == 404

    def test_non_member_usage_query_returns_404(self, client, sent_emails):
        _org, _ws, project = setup_eligible_model(client, sent_emails, "isolation-usage")
        outsider = new_client_for(client, sent_emails, "outsider-usage@example.com")

        resp = outsider.get(f"/projects/{project['id']}/ai/usage")
        assert resp.status_code == 404

    def test_non_member_dashboard_query_returns_404(self, client, sent_emails):
        org = setup_org(client, sent_emails, "isolation-dashboard")
        outsider = new_client_for(client, sent_emails, "outsider-dashboard@example.com")

        resp = outsider.get(f"/organizations/{org['id']}/ai/usage-dashboard")
        assert resp.status_code == 404
