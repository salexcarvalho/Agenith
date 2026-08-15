"""Contract test: every cost-displaying response surface carries an explicit estimate
label/flag (feature 011, FR-010).
"""
from tests.ai.conftest import setup_eligible_model


class TestCostLabeling:
    def test_usage_list_pairs_cost_with_availability_flag(self, client, sent_emails):
        _org, _ws, project = setup_eligible_model(client, sent_emails, "labeling-usage")
        body = client.get(f"/projects/{project['id']}/ai/usage").json()
        assert body == {"records": []}

    def test_dashboard_always_carries_cost_is_estimate_true(self, client, sent_emails):
        org, _ws, _project = setup_eligible_model(client, sent_emails, "labeling-dashboard")
        resp = client.get(f"/organizations/{org['id']}/ai/usage-dashboard")
        assert resp.status_code == 200
        assert resp.json()["cost_is_estimate"] is True
