"""Feature 031 US1 — plan generation from a current specification (T010)."""
import json

import httpx

from tests.ai.conftest import VALID_KEYS
from tests.tasks.conftest import setup_project


def _configure_eligible_model(client, org_id: str) -> None:
    client.post(f"/organizations/{org_id}/ai/providers/openai/credential", json={"api_key": VALID_KEYS["openai"]})
    entry = client.post(
        f"/organizations/{org_id}/ai/catalog", json={"provider": "openai", "model_id": "gpt-4.1", "capabilities": {}}
    ).json()
    client.patch(f"/organizations/{org_id}/ai/catalog/{entry['id']}", json={"enabled": True})


def _idea_with_current_spec(client, project_id: str, monkeypatch) -> dict:
    """APPROVED idea + AI-drafted spec + AUTO-policy approval → current spec, idea PLANNED."""
    from agenith.ideas.domain.entities import SPECIFICATION_SECTION_KEYS

    client.patch(f"/projects/{project_id}/agents/enablements/project-planner", json={"enabled": True})
    client.patch(f"/projects/{project_id}/agents/enablements/task-writing-assistant", json={"enabled": True})
    client.put(f"/project/{project_id}/approvals/policy/INTERNAL_WRITE", json={"autonomy_level": "AUTO"})

    idea = client.post(f"/projects/{project_id}/ideas", json={"title": "Exportação CSV"}).json()
    for state in ("PROPOSED", "IN_REVIEW", "APPROVED"):
        client.post(f"/ideas/{idea['id']}/transition", json={"to_state": state})

    def handler(request: httpx.Request) -> httpx.Response:
        prompt = json.loads(request.content)["messages"][0]["content"]
        payload: object
        if "JSON array of tasks" in prompt:
            payload = [
                {"title": "Criar migração", "description": "Tabela de exports", "priority": "HIGH"},
                {"title": "Endpoint de export", "description": "GET /exports", "priority": "MEDIUM"},
                {"title": "Botão na UI", "description": "Ação na lista", "priority": "LOW"},
            ]
        else:
            payload = {k: f"## {k}\nconteúdo" for k in SPECIFICATION_SECTION_KEYS}
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": json.dumps(payload)}, "finish_reason": "stop"}],
                  "usage": {"prompt_tokens": 60, "completion_tokens": 120}},
        )

    monkeypatch.setattr(
        "agenith.ai.domain.gateway.build_http_client",
        lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
    )

    spec = client.post(f"/projects/{project_id}/ideas/{idea['id']}/specifications").json()
    client.post(f"/projects/{project_id}/ideas/{idea['id']}/specifications/{spec['id']}/approve")
    return idea


class TestGenerateTaskPlan:
    def test_plan_from_current_spec_is_inert_and_traceable(self, client, sent_emails, monkeypatch):
        org, _ws, project = setup_project(client, sent_emails, "tp-happy")
        _configure_eligible_model(client, org["id"])
        idea = _idea_with_current_spec(client, project["id"], monkeypatch)

        response = client.post(f"/projects/{project['id']}/ideas/{idea['id']}/task-plans")
        assert response.status_code == 201, response.text
        plan = response.json()
        assert plan["status"] == "proposed"
        assert len(plan["entries"]) == 3
        assert all(e["title"] and e["description"] for e in plan["entries"])
        assert plan["entries"][0]["priority"] == "HIGH"

        # inert: no tasks exist yet (FR-003)
        tasks = client.get(f"/projects/{project['id']}/tasks").json()
        assert tasks == [] or tasks.get("tasks", []) == []

        run = client.get(f"/projects/{project['id']}/agents/runs/{plan['run_id']}").json()
        assert run["status"] == "completed" and run["agent_id"] == "task-writing-assistant"

    def test_idea_without_current_spec_rejected(self, client, sent_emails, monkeypatch):
        org, _ws, project = setup_project(client, sent_emails, "tp-nospec")
        _configure_eligible_model(client, org["id"])
        idea = client.post(f"/projects/{project['id']}/ideas", json={"title": "Sem spec"}).json()

        response = client.post(f"/projects/{project['id']}/ideas/{idea['id']}/task-plans")
        assert response.status_code == 409
        assert response.json()["detail"]["error"]["code"] == "no_current_specification"

    def test_invalid_output_fails_run_with_no_partial_plan(self, client, sent_emails, monkeypatch):
        org, _ws, project = setup_project(client, sent_emails, "tp-badout")
        _configure_eligible_model(client, org["id"])
        idea = _idea_with_current_spec(client, project["id"], monkeypatch)

        def handler(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": "[]"}, "finish_reason": "stop"}],
                      "usage": {"prompt_tokens": 10, "completion_tokens": 2}},
            )

        monkeypatch.setattr(
            "agenith.ai.domain.gateway.build_http_client",
            lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
        )
        response = client.post(f"/projects/{project['id']}/ideas/{idea['id']}/task-plans")
        assert response.status_code == 502
        plans = client.get(f"/projects/{project['id']}/ideas/{idea['id']}/task-plans").json()
        assert [p["status"] for p in plans] == ["failed"]

    def test_regenerate_supersedes_proposed(self, client, sent_emails, monkeypatch):
        org, _ws, project = setup_project(client, sent_emails, "tp-super")
        _configure_eligible_model(client, org["id"])
        idea = _idea_with_current_spec(client, project["id"], monkeypatch)

        first = client.post(f"/projects/{project['id']}/ideas/{idea['id']}/task-plans").json()
        second = client.post(f"/projects/{project['id']}/ideas/{idea['id']}/task-plans").json()
        assert second["id"] != first["id"]

        stale = client.get(f"/projects/{project['id']}/task-plans/{first['id']}").json()
        assert stale["status"] == "superseded"
