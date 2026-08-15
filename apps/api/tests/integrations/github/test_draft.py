import httpx

from tests.ai.conftest import VALID_KEYS
from tests.integrations.github.conftest import connect_and_link, setup_project_with_task


def _enable_writer(client, project_id):
    client.patch(
        f"/projects/{project_id}/agents/enablements/task-writing-assistant", json={"enabled": True}
    )


def _configure_eligible_model(client, org_id: str, provider: str = "openai", model_id: str = "gpt-4.1") -> None:
    client.post(f"/organizations/{org_id}/ai/providers/{provider}/credential", json={"api_key": VALID_KEYS[provider]})
    entry = client.post(
        f"/organizations/{org_id}/ai/catalog", json={"provider": provider, "model_id": model_id, "capabilities": {}}
    ).json()
    client.patch(f"/organizations/{org_id}/ai/catalog/{entry['id']}", json={"enabled": True})


class TestDraft:
    def test_request_assistance_runs_agent_and_produces_editable_draft(self, client, sent_emails, monkeypatch):
        org, _, project, task = setup_project_with_task(client, sent_emails, "draft-generate")
        connect_and_link(client, org["id"], project["id"], monkeypatch)
        _enable_writer(client, project["id"])

        resp = client.post(f"/tasks/{task['id']}/integrations/github/draft", json={"instruction": "summarize"})
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["status"] == "draft"
        assert "title" in body and "body" in body

        from agenith.agents.domain.catalog import get_agent

        agent = get_agent("task-writing-assistant")
        skill = next(s for s in agent.skills if s.id == "draft_task")
        assert skill.risk_class == "GENERATE"

    def test_manual_draft_freely_editable_before_submission(self, client, sent_emails, monkeypatch):
        org, _, project, task = setup_project_with_task(client, sent_emails, "draft-manual")
        connect_and_link(client, org["id"], project["id"], monkeypatch)

        first = client.post(
            f"/tasks/{task['id']}/integrations/github/draft", json={"title": "Draft A", "body": "Body A"}
        ).json()
        assert first["title"] == "Draft A"

        second = client.post(
            f"/tasks/{task['id']}/integrations/github/draft", json={"title": "Draft B", "body": "Body B"}
        ).json()
        assert second["title"] == "Draft B"

    def test_gateway_failure_leaves_manual_entry_available(self, client, sent_emails, monkeypatch):
        org, _, project, task = setup_project_with_task(client, sent_emails, "draft-gwfail")
        connect_and_link(client, org["id"], project["id"], monkeypatch)
        _configure_eligible_model(client, org["id"])
        _enable_writer(client, project["id"])

        def failing_handler(request):
            return httpx.Response(500, json={"error": "boom"})

        monkeypatch.setattr(
            "agenith.ai.domain.gateway.build_http_client",
            lambda transport=None: httpx.Client(transport=httpx.MockTransport(failing_handler)),
        )

        resp = client.post(f"/tasks/{task['id']}/integrations/github/draft", json={"instruction": "summarize"})
        assert resp.status_code == 201
        assert resp.json()["status"] == "unavailable"

        manual = client.post(
            f"/tasks/{task['id']}/integrations/github/draft", json={"title": "Manual Title", "body": "Manual Body"}
        )
        assert manual.status_code == 201
        assert manual.json()["title"] == "Manual Title"
