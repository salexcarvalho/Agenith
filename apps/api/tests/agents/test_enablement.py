from tests.agents.conftest import setup_project


class TestEnablement:
    def test_enable_agent_appears_available(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "enable")
        resp = client.patch(
            f"/projects/{project['id']}/agents/enablements/idea-analyst", json={"enabled": True}
        )
        assert resp.status_code == 200
        assert resp.json()["enabled"] is True

        listing = client.get(f"/projects/{project['id']}/agents/enablements").json()
        assert any(e["agent_id"] == "idea-analyst" and e["enabled"] for e in listing)

    def test_disable_agent_no_longer_available(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "disable")
        client.patch(f"/projects/{project['id']}/agents/enablements/idea-analyst", json={"enabled": True})
        resp = client.patch(
            f"/projects/{project['id']}/agents/enablements/idea-analyst", json={"enabled": False}
        )
        assert resp.status_code == 200
        assert resp.json()["enabled"] is False

    def test_enable_unknown_agent_rejected(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "unknown")
        resp = client.patch(
            f"/projects/{project['id']}/agents/enablements/not-a-real-agent", json={"enabled": True}
        )
        assert resp.status_code == 400
        assert resp.json()["detail"]["error"]["code"] == "unknown_agent"

    def test_disabling_mid_run_does_not_abort_completed_run(self, client, sent_emails):
        """FR-005/Edge Cases: disabling an agent must not retroactively affect an existing run."""
        _, _, project = setup_project(client, sent_emails, "disable-inflight")
        client.patch(f"/projects/{project['id']}/agents/enablements/idea-analyst", json={"enabled": True})
        run = client.post(
            f"/projects/{project['id']}/agents/runs",
            json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "Analyze this idea"},
        ).json()

        client.patch(f"/projects/{project['id']}/agents/enablements/idea-analyst", json={"enabled": False})

        fetched = client.get(f"/projects/{project['id']}/agents/runs/{run['id']}").json()
        assert fetched["status"] == "completed"
