"""Feature 029 US1 — cost-free guards and failure containment (T012)."""
import json

import httpx

from tests.brainstorm.conftest import setup_project
from tests.brainstorm.test_trigger_analysis import (
    _add_cards,
    _configure_eligible_model,
    _enable_analyst,
)


class TestTriggerGuards:
    def test_empty_board_rejected_before_any_run(self, client, sent_emails):
        org, _ws, project = setup_project(client, sent_emails, "an-empty")
        _configure_eligible_model(client, org["id"])
        _enable_analyst(client, project["id"])

        response = client.post(f"/projects/{project['id']}/brainstorm/analyses")
        assert response.status_code == 400
        assert response.json()["detail"]["error"]["code"] == "board_empty"
        runs = client.get(f"/projects/{project['id']}/agents/runs").json()
        assert runs == []

    def test_no_model_configured_rejected_before_any_run(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "an-nomodel")
        _enable_analyst(client, project["id"])
        _add_cards(client, project["id"], ["One"])

        response = client.post(f"/projects/{project['id']}/brainstorm/analyses")
        assert response.status_code == 422
        assert response.json()["detail"]["error"]["code"] == "no_model_configured"
        assert client.get(f"/projects/{project['id']}/agents/runs").json() == []

    def test_provider_failure_marks_run_and_analysis_failed_with_no_partial_proposal(
        self, client, sent_emails, monkeypatch
    ):
        org, _ws, project = setup_project(client, sent_emails, "an-provfail")
        _configure_eligible_model(client, org["id"])
        _enable_analyst(client, project["id"])
        _add_cards(client, project["id"], ["One", "Two"])

        def handler(request):
            return httpx.Response(500, json={"error": "upstream down"})

        monkeypatch.setattr(
            "agenith.ai.domain.gateway.build_http_client",
            lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
        )

        response = client.post(f"/projects/{project['id']}/brainstorm/analyses")
        assert response.status_code == 502
        assert response.json()["detail"]["error"]["code"] == "provider_call_failed"
        # no applicable proposal exists (FR: model failure -> no partial proposal)
        current = client.get(f"/projects/{project['id']}/brainstorm/analyses/current")
        assert current.status_code == 404
        runs = client.get(f"/projects/{project['id']}/agents/runs").json()
        assert len(runs) == 1 and runs[0]["status"] == "failed"

    def test_invalid_model_output_fails_the_run_never_a_partial_proposal(
        self, client, sent_emails, monkeypatch
    ):
        org, _ws, project = setup_project(client, sent_emails, "an-badout")
        _configure_eligible_model(client, org["id"])
        _enable_analyst(client, project["id"])
        _add_cards(client, project["id"], ["One", "Two"])

        def handler(request):
            # classifies only ONE of the two cards — must be rejected wholesale
            prompt = json.loads(request.content)["messages"][0]["content"]
            card_ids = [line.split("card_id: ")[1] for line in prompt.splitlines() if "card_id: " in line]
            partial = [{"card_id": card_ids[0], "group": "Viable", "justification": "ok"}]
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": json.dumps(partial)}, "finish_reason": "stop"}],
                      "usage": {"prompt_tokens": 10, "completion_tokens": 5}},
            )

        monkeypatch.setattr(
            "agenith.ai.domain.gateway.build_http_client",
            lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
        )

        response = client.post(f"/projects/{project['id']}/brainstorm/analyses")
        assert response.status_code == 502
        assert response.json()["detail"]["error"]["code"] == "invalid_model_output"
        assert client.get(f"/projects/{project['id']}/brainstorm/analyses/current").status_code == 404

    def test_board_over_cap_rejected(self, client, sent_emails, monkeypatch):
        org, _ws, project = setup_project(client, sent_emails, "an-cap")
        _configure_eligible_model(client, org["id"])
        _enable_analyst(client, project["id"])
        # patch the cap down so the test doesn't create 121 real cards
        monkeypatch.setattr(
            "agenith.brainstorm.application.trigger_analysis.BOARD_ANALYSIS_CARD_CAP", 2
        )
        _add_cards(client, project["id"], ["One", "Two", "Three"])

        response = client.post(f"/projects/{project['id']}/brainstorm/analyses")
        assert response.status_code == 400
        assert response.json()["detail"]["error"]["code"] == "board_too_large"
