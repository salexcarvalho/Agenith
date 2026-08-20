"""Feature 029 US1 — trigger produces a run-backed, board-inert proposal (T011)."""
import json

import httpx

from tests.ai.conftest import VALID_KEYS
from tests.brainstorm.conftest import setup_project


def _configure_eligible_model(client, org_id: str) -> None:
    client.post(f"/organizations/{org_id}/ai/providers/openai/credential", json={"api_key": VALID_KEYS["openai"]})
    entry = client.post(
        f"/organizations/{org_id}/ai/catalog", json={"provider": "openai", "model_id": "gpt-4.1", "capabilities": {}}
    ).json()
    client.patch(f"/organizations/{org_id}/ai/catalog/{entry['id']}", json={"enabled": True})


def _enable_analyst(client, project_id: str) -> None:
    client.patch(f"/projects/{project_id}/agents/enablements/idea-analyst", json={"enabled": True})


def _add_cards(client, project_id: str, titles: list[str]) -> list[str]:
    card_ids = []
    for title in titles:
        card = client.post(
            f"/projects/{project_id}/brainstorm/cards",
            json={"position_x": 0, "position_y": 0, "idea": {"mode": "new", "title": title}},
        ).json()
        card_ids.append(card["id"])
    return card_ids


def _mock_openai_classification(monkeypatch, classifier):
    """Answer any gateway call with a classification built from the request's own card ids."""

    def handler(request: httpx.Request) -> httpx.Response:
        prompt = json.loads(request.content)["messages"][0]["content"]
        card_ids = [line.split("card_id: ")[1] for line in prompt.splitlines() if "card_id: " in line]
        body = {
            "choices": [{"message": {"content": json.dumps(classifier(card_ids))}, "finish_reason": "stop"}],
            "usage": {"prompt_tokens": 40, "completion_tokens": 20},
        }
        return httpx.Response(200, json=body)

    monkeypatch.setattr(
        "agenith.ai.domain.gateway.build_http_client",
        lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
    )


def _default_classifier(card_ids):
    groups = ["Viable", "Needs analysis", "Not viable"]
    return [
        {"card_id": cid, "group": groups[i % 3], "justification": f"reason {i}"}
        for i, cid in enumerate(card_ids)
    ]


class TestTriggerAnalysis:
    def test_trigger_creates_proposal_covering_every_card_without_touching_the_board(
        self, client, sent_emails, monkeypatch
    ):
        org, _ws, project = setup_project(client, sent_emails, "an-happy")
        _configure_eligible_model(client, org["id"])
        _enable_analyst(client, project["id"])
        card_ids = _add_cards(client, project["id"], ["Dark mode", "CSV export", "AI everything"])
        _mock_openai_classification(monkeypatch, _default_classifier)

        response = client.post(f"/projects/{project['id']}/brainstorm/analyses")
        assert response.status_code == 201, response.text
        analysis = response.json()
        assert analysis["status"] == "proposed"

        entries = [e for g in analysis["groups"] for e in g["entries"]]
        assert sorted(e["card_id"] for e in entries) == sorted(card_ids)
        assert all(e["justification"] for e in entries)
        assert all(e["resolution"] == "pending" for e in entries)
        assert [g["name"] for g in analysis["groups"]] == ["Viable", "Needs analysis", "Not viable"]

        # FR-006: producing a proposal is board-inert.
        canvas = client.get(f"/projects/{project['id']}/brainstorm/canvas").json()
        assert canvas["lanes"] == []
        assert all(card["lane_id"] is None for card in canvas["cards"])

        # FR-002: full run traceability with a real usage record.
        run = client.get(f"/projects/{project['id']}/agents/runs/{analysis['run_id']}").json()
        assert run["status"] == "completed"
        assert run["model_provider"] == "openai"

        # current returns the same proposal
        current = client.get(f"/projects/{project['id']}/brainstorm/analyses/current").json()
        assert current["id"] == analysis["id"]

    def test_rerun_supersedes_previous_proposal_keeping_run_history(self, client, sent_emails, monkeypatch):
        org, _ws, project = setup_project(client, sent_emails, "an-rerun")
        _configure_eligible_model(client, org["id"])
        _enable_analyst(client, project["id"])
        _add_cards(client, project["id"], ["One", "Two"])
        _mock_openai_classification(monkeypatch, _default_classifier)

        first = client.post(f"/projects/{project['id']}/brainstorm/analyses").json()
        second = client.post(f"/projects/{project['id']}/brainstorm/analyses").json()
        assert second["id"] != first["id"]

        stale = client.get(f"/projects/{project['id']}/brainstorm/analyses/{first['id']}").json()
        assert stale["status"] == "superseded"
        current = client.get(f"/projects/{project['id']}/brainstorm/analyses/current").json()
        assert current["id"] == second["id"]
        # both runs still inspectable (FR-014)
        for analysis in (first, second):
            run = client.get(f"/projects/{project['id']}/agents/runs/{analysis['run_id']}")
            assert run.status_code == 200

    def test_group_rename_before_apply(self, client, sent_emails, monkeypatch):
        org, _ws, project = setup_project(client, sent_emails, "an-rename")
        _configure_eligible_model(client, org["id"])
        _enable_analyst(client, project["id"])
        _add_cards(client, project["id"], ["One"])
        _mock_openai_classification(monkeypatch, _default_classifier)

        analysis = client.post(f"/projects/{project['id']}/brainstorm/analyses").json()
        group_id = analysis["groups"][0]["id"]
        renamed = client.patch(
            f"/projects/{project['id']}/brainstorm/analyses/{analysis['id']}/groups/{group_id}",
            json={"name": "Prontas para planejar"},
        )
        assert renamed.status_code == 200, renamed.text
        assert renamed.json()["name"] == "Prontas para planejar"
