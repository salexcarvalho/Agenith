import httpx

from tests.ai.conftest import VALID_KEYS
from tests.speckit.conftest import create_approved_idea, setup_project


def _enable_reviewer(client, project_id):
    client.patch(f"/projects/{project_id}/agents/enablements/specification-reviewer", json={"enabled": True})


def _configure_eligible_model(client, org_id: str, provider: str = "openai", model_id: str = "gpt-4.1") -> None:
    client.post(f"/organizations/{org_id}/ai/providers/{provider}/credential", json={"api_key": VALID_KEYS[provider]})
    entry = client.post(
        f"/organizations/{org_id}/ai/catalog", json={"provider": provider, "model_id": model_id, "capabilities": {}}
    ).json()
    client.patch(f"/organizations/{org_id}/ai/catalog/{entry['id']}", json={"enabled": True})


class TestDraftAssistance:
    def test_request_assistance_runs_at_generate_risk_class(self, client, sent_emails):
        _org, _, project = setup_project(client, sent_emails, "draft-generate")
        idea = create_approved_idea(client, project["id"])
        context = client.post(
            f"/projects/{project['id']}/speckit/contexts", json={"idea_ids": [idea["id"]], "task_ids": []}
        ).json()
        _enable_reviewer(client, project["id"])

        resp = client.post(
            f"/projects/{project['id']}/speckit/contexts/{context['id']}/draft-assistance",
            json={"instruction": "summarize the rationale"},
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["status"] == "pending"
        assert body["suggested_content"]

        from agenith.agents.domain.catalog import get_agent

        agent = get_agent("specification-reviewer")
        skill = next(s for s in agent.skills if s.id == "review_spec")
        assert skill.risk_class == "GENERATE"

    def test_accept_amends_context_decline_leaves_unchanged(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "draft-accept")
        idea = create_approved_idea(client, project["id"])
        context = client.post(
            f"/projects/{project['id']}/speckit/contexts", json={"idea_ids": [idea["id"]], "task_ids": []}
        ).json()
        _enable_reviewer(client, project["id"])
        original_snapshot = context["content_snapshot"]

        suggestion = client.post(
            f"/projects/{project['id']}/speckit/contexts/{context['id']}/draft-assistance",
            json={"instruction": "polish"},
        ).json()

        decline = client.post(
            f"/projects/{project['id']}/speckit/draft-suggestions/{suggestion['id']}/decide",
            json={"decision": "decline"},
        ).json()
        assert decline["status"] == "declined"
        unchanged = client.get(f"/projects/{project['id']}/speckit/contexts/{context['id']}").json()
        assert unchanged["content_snapshot"] == original_snapshot

        suggestion2 = client.post(
            f"/projects/{project['id']}/speckit/contexts/{context['id']}/draft-assistance",
            json={"instruction": "polish again"},
        ).json()
        accept = client.post(
            f"/projects/{project['id']}/speckit/draft-suggestions/{suggestion2['id']}/decide",
            json={"decision": "accept"},
        ).json()
        assert accept["status"] == "accepted"
        amended = client.get(f"/projects/{project['id']}/speckit/contexts/{context['id']}").json()
        assert suggestion2["suggested_content"] in amended["content_snapshot"]

    def test_gateway_failure_leaves_context_unaffected_and_export_still_possible(self, client, sent_emails, monkeypatch):
        org, _, project = setup_project(client, sent_emails, "draft-gwfail")
        _configure_eligible_model(client, org["id"])
        idea = create_approved_idea(client, project["id"])
        context = client.post(
            f"/projects/{project['id']}/speckit/contexts", json={"idea_ids": [idea["id"]], "task_ids": []}
        ).json()
        original_snapshot = context["content_snapshot"]
        _enable_reviewer(client, project["id"])

        def handler(request):
            return httpx.Response(500, json={"error": "boom"})

        monkeypatch.setattr(
            "agenith.ai.domain.gateway.build_http_client",
            lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
        )

        resp = client.post(
            f"/projects/{project['id']}/speckit/contexts/{context['id']}/draft-assistance",
            json={"instruction": "polish"},
        )
        assert resp.status_code == 200
        assert resp.json()["status"] == "unavailable"

        unaffected = client.get(f"/projects/{project['id']}/speckit/contexts/{context['id']}").json()
        assert unaffected["content_snapshot"] == original_snapshot

        export_resp = client.post(f"/projects/{project['id']}/speckit/contexts/{context['id']}/export")
        assert export_resp.status_code == 202
