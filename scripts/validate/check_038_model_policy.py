"""Feature 038 — OpenRouter + model policy.

Policy CRUD/validation and the OpenRouter key-format boundary run live; actual provider
invocations (including the fallback retry) are covered by integration tests with a stubbed
transport — the same split as 010/011's validators.
"""
from __future__ import annotations

from check_004_rbac import _bootstrap
from harness import Report


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("038 openrouter-model-policy")
    owner, org, workspace, _project = _bootstrap(suffix, "t38owner")
    org_id, ws_id = org["id"], workspace["id"]

    # Same move as check_010: ensure an explicit workspace OWNER membership row exists
    # (org creation alone doesn't materialize one) so AI_OVERRIDE_MANAGE resolves.
    owner_id = owner.get("/users/me")[1]["id"]
    owner.patch(f"/workspaces/{ws_id}/members/{owner_id}", {"role": "OWNER"})

    status, bad_key, _ = owner.post(
        f"/organizations/{org_id}/ai/providers/openrouter/credential", {"api_key": "sk-wrong"}
    )
    report.expect_status("malformed OpenRouter key rejected", status, 400, bad_key)

    status, credential, _ = owner.post(
        f"/organizations/{org_id}/ai/providers/openrouter/credential",
        {"api_key": "sk-or-" + "a" * 24},
    )
    report.expect_status("well-formed OpenRouter key accepted (format-checked only)", status, 201, credential)

    entry = owner.post(
        f"/organizations/{org_id}/ai/catalog",
        {"provider": "openrouter", "model_id": "qwen/qwen3-coder", "capabilities": {}},
    )[1]
    owner.patch(f"/organizations/{org_id}/ai/catalog/{entry['id']}", {"enabled": True})

    status, empty, _ = owner.get(f"/workspaces/{ws_id}/ai/model-policy")
    report.expect_status("policy read returns 200", status, 200, empty)
    report.check("policy defaults empty", empty.get("default_entry_id") is None, f"body={empty!r}")

    status, saved, _ = owner.put(
        f"/workspaces/{ws_id}/ai/model-policy",
        {"default_entry_id": entry["id"], "fallback_entry_id": None, "agent_overrides": {}},
    )
    report.expect_status("policy PUT with an enabled entry succeeds", status, 200, saved)

    status, ineligible, _ = owner.put(
        f"/workspaces/{ws_id}/ai/model-policy",
        {"default_entry_id": "00000000-0000-0000-0000-000000000038", "agent_overrides": {}},
    )
    report.expect_status("unknown/disabled entry rejected", status, 400, ineligible)
    report.check("rejection names entry_not_eligible", "entry_not_eligible" in str(ineligible), f"body={ineligible!r}")

    status, bad_agent, _ = owner.put(
        f"/workspaces/{ws_id}/ai/model-policy",
        {"default_entry_id": entry["id"], "agent_overrides": {"ghost-agent": entry["id"]}},
    )
    report.expect_status("unknown agent override rejected", status, 400, bad_agent)

    report.skip(
        "gateway invocation via OpenRouter and the single fallback retry",
        "real provider calls are out of scope for this harness (011 decision); covered by "
        "apps/api/tests/ai/test_openrouter.py and tests/agents/test_model_fallback.py",
    )
    return report, {}
