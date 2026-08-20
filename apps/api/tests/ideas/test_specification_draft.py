"""Feature 030 US1 — a structured, run-traceable draft from an APPROVED idea (T010)."""
import json

import httpx

from agenith.ideas.domain.entities import SPECIFICATION_SECTION_KEYS
from tests.ai.conftest import VALID_KEYS
from tests.ideas.conftest import setup_project


def _configure_eligible_model(client, org_id: str) -> None:
    client.post(f"/organizations/{org_id}/ai/providers/openai/credential", json={"api_key": VALID_KEYS["openai"]})
    entry = client.post(
        f"/organizations/{org_id}/ai/catalog", json={"provider": "openai", "model_id": "gpt-4.1", "capabilities": {}}
    ).json()
    client.patch(f"/organizations/{org_id}/ai/catalog/{entry['id']}", json={"enabled": True})


def _approved_idea(client, project_id: str, title: str = "Exportar CSV") -> dict:
    idea = client.post(f"/projects/{project_id}/ideas", json={"title": title}).json()
    for state in ("PROPOSED", "IN_REVIEW", "APPROVED"):
        client.post(f"/ideas/{idea['id']}/transition", json={"to_state": state})
    return idea


def _mock_spec_output(monkeypatch, transform=None):
    def handler(request: httpx.Request) -> httpx.Response:
        sections = {k: f"## {k}\ncontent" for k in SPECIFICATION_SECTION_KEYS}
        if transform:
            sections = transform(sections)
        body = {
            "choices": [{"message": {"content": json.dumps(sections)}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 50, "completion_tokens": 200},
        }
        return httpx.Response(200, json=body)

    monkeypatch.setattr(
        "agenith.ai.domain.gateway.build_http_client",
        lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
    )


class TestDraftSpecification:
    def test_draft_from_approved_idea_has_all_sections_and_run(self, client, sent_emails, monkeypatch):
        org, _ws, project = setup_project(client, sent_emails, "spec-happy")
        _configure_eligible_model(client, org["id"])
        idea = _approved_idea(client, project["id"])
        client.post(f"/ideas/{idea['id']}/comments", json={"body": "Precisa suportar Excel também"})
        _mock_spec_output(monkeypatch)

        response = client.post(f"/projects/{project['id']}/ideas/{idea['id']}/specifications")
        assert response.status_code == 201, response.text
        spec = response.json()
        assert spec["version"] == 1 and spec["status"] == "draft"
        assert sorted(spec["sections"].keys()) == sorted(SPECIFICATION_SECTION_KEYS)
        assert all(spec["sections"][k] for k in SPECIFICATION_SECTION_KEYS)

        run = client.get(f"/projects/{project['id']}/agents/runs/{spec['source_run_id']}").json()
        assert run["status"] == "completed" and run["agent_id"] == "project-planner"

        # drafting never changes the idea's state (approval does, US2)
        assert client.get(f"/ideas/{idea['id']}").json()["state"] == "APPROVED"

    def test_non_approved_idea_rejected_with_state(self, client, sent_emails, monkeypatch):
        org, _ws, project = setup_project(client, sent_emails, "spec-state")
        _configure_eligible_model(client, org["id"])
        idea = client.post(f"/projects/{project['id']}/ideas", json={"title": "Cedo demais"}).json()
        _mock_spec_output(monkeypatch)

        response = client.post(f"/projects/{project['id']}/ideas/{idea['id']}/specifications")
        assert response.status_code == 409
        detail = response.json()["detail"]["error"]
        assert detail["code"] == "idea_not_approved" and detail["state"] == "DRAFT"
        assert client.get(f"/projects/{project['id']}/agents/runs").json() == []

    def test_no_model_configured_rejected_before_any_run(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "spec-nomodel")
        idea = _approved_idea(client, project["id"])

        response = client.post(f"/projects/{project['id']}/ideas/{idea['id']}/specifications")
        assert response.status_code == 422
        assert client.get(f"/projects/{project['id']}/agents/runs").json() == []

    def test_missing_section_fails_run_with_no_partial_draft(self, client, sent_emails, monkeypatch):
        org, _ws, project = setup_project(client, sent_emails, "spec-badout")
        _configure_eligible_model(client, org["id"])
        idea = _approved_idea(client, project["id"])

        def drop_risks(sections):
            del sections["risks"]
            return sections

        _mock_spec_output(monkeypatch, drop_risks)
        response = client.post(f"/projects/{project['id']}/ideas/{idea['id']}/specifications")
        assert response.status_code == 502
        assert response.json()["detail"]["error"]["code"] == "invalid_model_output"

        versions = client.get(f"/projects/{project['id']}/ideas/{idea['id']}/specifications").json()
        assert [v["status"] for v in versions] == ["failed"]
        current = client.get(f"/projects/{project['id']}/ideas/{idea['id']}/specifications/current")
        assert current.status_code == 404

    def test_versions_increment_across_drafts(self, client, sent_emails, monkeypatch):
        org, _ws, project = setup_project(client, sent_emails, "spec-vers")
        _configure_eligible_model(client, org["id"])
        idea = _approved_idea(client, project["id"])
        _mock_spec_output(monkeypatch)

        v1 = client.post(f"/projects/{project['id']}/ideas/{idea['id']}/specifications").json()
        v2 = client.post(f"/projects/{project['id']}/ideas/{idea['id']}/specifications").json()
        assert (v1["version"], v2["version"]) == (1, 2)
        listing = client.get(f"/projects/{project['id']}/ideas/{idea['id']}/specifications").json()
        assert [v["version"] for v in listing] == [2, 1]  # newest first
