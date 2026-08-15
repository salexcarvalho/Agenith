"""A 012 AgentRun execution produces telemetry containing its execution ID (feature 021, FR-008,
SC-004)."""
from tests.observability.conftest import capture_structured_logs, setup_project


def enable(test_client, project_id: str, agent_id: str = "idea-analyst"):
    return test_client.patch(f"/projects/{project_id}/agents/enablements/{agent_id}", json={"enabled": True}).json()


class TestAgentRunCorrelation:
    def test_run_id_appears_in_telemetry_produced_during_execution(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "agentrun-corr")
        enable(client, project["id"])

        with capture_structured_logs() as entries:
            resp = client.post(
                f"/projects/{project['id']}/agents/runs",
                json={"agent_id": "idea-analyst", "skill_id": None, "request_content": "Analyze this idea"},
            )
            assert resp.status_code == 201
            run_id = resp.json()["id"]

            assert any(e.get("run_id") == run_id for e in entries()), f"no log line carried run_id={run_id}"
