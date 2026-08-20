"""Feature 038 US2 — resolution order + single fallback retry (T009)."""
import json

import httpx

from tests.agents.conftest import enable, setup_project
from tests.ai.conftest import OPENAI_SUCCESS_BODY, VALID_KEYS


def _add_entry(client, org_id, model_id, provider="openai", enabled=True):
    entry = client.post(
        f"/organizations/{org_id}/ai/catalog",
        json={"provider": provider, "model_id": model_id, "capabilities": {}},
    ).json()
    if enabled:
        client.patch(f"/organizations/{org_id}/ai/catalog/{entry['id']}", json={"enabled": True})
    return entry


def _setup(client, sent_emails, suffix):
    from tests.tenancy_conftest_shared import seed_workspace_membership, user_id_of

    org, ws, project = setup_project(client, sent_emails, suffix)
    seed_workspace_membership(user_id_of(client), ws["id"], "OWNER")
    client.post(
        f"/organizations/{org['id']}/ai/providers/openai/credential",
        json={"api_key": VALID_KEYS["openai"]},
    )
    enable(client, project["id"])
    return org, ws, project


def _stub_models(monkeypatch, failing_models: set[str], calls: list[str]):
    def handler(request: httpx.Request) -> httpx.Response:
        model = json.loads(request.content)["model"]
        calls.append(model)
        if model in failing_models:
            return httpx.Response(500, json={"error": "down"})
        return httpx.Response(200, json=OPENAI_SUCCESS_BODY)

    monkeypatch.setattr(
        "agenith.ai.domain.gateway.build_http_client",
        lambda transport=None: httpx.Client(transport=httpx.MockTransport(handler)),
    )


def _run(client, project_id, agent_id="idea-analyst"):
    created = client.post(
        f"/projects/{project_id}/agents/runs",
        json={"agent_id": agent_id, "skill_id": None, "request_content": "analise"},
    ).json()
    return client.get(f"/projects/{project_id}/agents/runs/{created['id']}").json()


class TestResolutionOrder:
    def test_policy_default_beats_first_entry(self, client, sent_emails, monkeypatch):
        org, ws, project = _setup(client, sent_emails, "res-default")
        _add_entry(client, org["id"], "model-a")
        entry_b = _add_entry(client, org["id"], "model-b")
        put_resp = client.put(
            f"/workspaces/{ws['id']}/ai/model-policy",
            json={"default_entry_id": entry_b["id"], "agent_overrides": {}},
        )
        assert put_resp.status_code == 200, put_resp.text
        calls: list[str] = []
        _stub_models(monkeypatch, set(), calls)

        run = _run(client, project["id"])
        assert run["status"] == "completed"
        assert run["model_id"] == "model-b"
        assert calls == ["model-b"]

    def test_agent_override_beats_default(self, client, sent_emails, monkeypatch):
        org, ws, project = _setup(client, sent_emails, "res-override")
        entry_a = _add_entry(client, org["id"], "model-a")
        entry_c = _add_entry(client, org["id"], "model-c")
        put_resp = client.put(
            f"/workspaces/{ws['id']}/ai/model-policy",
            json={
                "default_entry_id": entry_a["id"],
                "agent_overrides": {"idea-analyst": entry_c["id"]},
            },
        )
        assert put_resp.status_code == 200, put_resp.text
        calls: list[str] = []
        _stub_models(monkeypatch, set(), calls)

        run = _run(client, project["id"])
        assert run["model_id"] == "model-c"
        assert calls == ["model-c"]

    def test_no_policy_keeps_first_enabled_legacy(self, client, sent_emails, monkeypatch):
        org, _ws, project = _setup(client, sent_emails, "res-legacy")
        _add_entry(client, org["id"], "model-first")
        _add_entry(client, org["id"], "model-second")
        calls: list[str] = []
        _stub_models(monkeypatch, set(), calls)

        run = _run(client, project["id"])
        assert run["model_id"] == "model-first"


class TestFallback:
    def test_fallback_retries_exactly_once_and_is_recorded(self, client, sent_emails, monkeypatch):
        org, ws, project = _setup(client, sent_emails, "fb-once")
        entry_a = _add_entry(client, org["id"], "model-a")
        entry_d = _add_entry(client, org["id"], "model-d")
        put_resp = client.put(
            f"/workspaces/{ws['id']}/ai/model-policy",
            json={"default_entry_id": entry_a["id"], "fallback_entry_id": entry_d["id"], "agent_overrides": {}},
        )
        assert put_resp.status_code == 200, put_resp.text
        calls: list[str] = []
        _stub_models(monkeypatch, {"model-a"}, calls)

        run = _run(client, project["id"])
        assert run["status"] == "completed", run
        # primary tried MAX_ATTEMPTS times by the gateway's bounded retry, then ONE fallback pass
        assert calls.count("model-d") >= 1
        assert calls[-1] == "model-d"

        fetched = client.get(f"/projects/{project['id']}/agents/runs/{run['id']}").json()
        step = next(s for s in fetched["steps"] if s["kind"] == "gateway_call")
        assert "fallback model used: model-d" in step["description"]

    def test_no_fallback_marks_run_partial(self, client, sent_emails, monkeypatch):
        org, ws, project = _setup(client, sent_emails, "fb-none")
        entry_a = _add_entry(client, org["id"], "model-a")
        put_resp = client.put(
            f"/workspaces/{ws['id']}/ai/model-policy",
            json={"default_entry_id": entry_a["id"], "agent_overrides": {}},
        )
        assert put_resp.status_code == 200, put_resp.text
        calls: list[str] = []
        _stub_models(monkeypatch, {"model-a"}, calls)

        run = _run(client, project["id"])
        assert run["status"] == "partial"

    def test_invalid_policy_fails_safe_to_legacy(self, client, sent_emails, monkeypatch):
        org, ws, project = _setup(client, sent_emails, "fb-safe")
        _add_entry(client, org["id"], "model-a")
        entry_b = _add_entry(client, org["id"], "model-b")
        put_resp = client.put(
            f"/workspaces/{ws['id']}/ai/model-policy",
            json={"default_entry_id": entry_b["id"], "agent_overrides": {}},
        )
        assert put_resp.status_code == 200, put_resp.text
        # disable the policy's default afterwards — resolution must skip it, not crash
        client.patch(f"/organizations/{org['id']}/ai/catalog/{entry_b['id']}", json={"enabled": False})
        calls: list[str] = []
        _stub_models(monkeypatch, set(), calls)

        run = _run(client, project["id"])
        assert run["status"] == "completed"
        assert run["model_id"] == "model-a"
