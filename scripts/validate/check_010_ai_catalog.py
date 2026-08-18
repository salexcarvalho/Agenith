"""Feature 010 — AI Provider & Model Catalog.

Mirrors specs/010-ai-provider-model-catalog/quickstart.md validation scenarios 1-3.
Note: quickstart.md's curl examples are all prefixed `/api/...`; the actual API has no `/api`
prefix (confirmed against the router) — verified live below and fixed in the doc.
"""
from __future__ import annotations

from check_004_rbac import _bootstrap, _onboard
from check_003_tenancy import new_verified_user
from harness import Report

FAKE_KEY_1 = "sk-e2e-test-AAAAAAAAAAAAAAAAAAAAAAAAAAAA1111"
FAKE_KEY_2 = "sk-e2e-test-BBBBBBBBBBBBBBBBBBBBBBBBBBBB2222"


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("010 ai-provider-model-catalog")
    owner, org, workspace, project = _bootstrap(suffix, "t10owner")
    org_id, workspace_id = org["id"], workspace["id"]
    owner_id = owner.get("/users/me")[1]["id"]

    # All workspace-scoped AI endpoints below require an explicit WorkspaceMembership (contract:
    # "404 No Workspace membership"), which creating the Organization/Workspace does NOT grant —
    # quickstart.md never mentions this prerequisite. Establish it the same way a real caller
    # would: 004's `PATCH /workspaces/{id}/members/{user_id}`.
    status, _, _ = owner.patch(f"/workspaces/{workspace_id}/members/{owner_id}", {"role": "OWNER"})
    if status not in (200, 201):
        raise RuntimeError(f"could not grant the owner a WorkspaceMembership ({status})")

    # --- Scenario 1: Configure and mask a credential (US1) ---
    status, cred, _ = owner.post(
        f"/organizations/{org_id}/ai/providers/openai/credential", {"api_key": FAKE_KEY_1}
    )
    report.expect_status("configuring a credential returns 201", status, 201, cred)
    report.check(
        "response contains only a masked display, never the raw key",
        "masked_display" in (cred or {}) and FAKE_KEY_1 not in str(cred),
        f"cred={cred!r}",
    )

    status, providers, _ = owner.get(f"/organizations/{org_id}/ai/providers")
    report.expect_status("listing providers returns 200", status, 200, providers)
    listed = next((p for p in (providers or {}).get("providers", []) if p["provider"] == "openai"), None)
    report.check(
        "the provider is listed, masked, never the raw key",
        listed is not None and FAKE_KEY_1 not in str(listed),
        f"listed={listed!r}",
    )

    member = new_verified_user(suffix, "t10member")
    onboarded = _onboard(owner, project["id"], member, "EDITOR")
    report.check("member was onboarded (gets an org MEMBER role via accept-invitation)", onboarded is not None, f"onboarded={onboarded!r}")

    status, forbidden, _ = member.post(
        f"/organizations/{org_id}/ai/providers/openai/credential", {"api_key": FAKE_KEY_2}
    )
    report.expect_status("a non-OWNER org member configuring a credential is rejected", status, 403, forbidden)

    status, rotated, _ = owner.post(
        f"/organizations/{org_id}/ai/providers/openai/credential", {"api_key": FAKE_KEY_2}
    )
    report.expect_status("rotating the credential (re-POST) returns 200", status, 200, rotated)
    report.check(
        "rotated masked_display reflects the new key's tail, and the raw key never leaks",
        (rotated or {}).get("masked_display") != (cred or {}).get("masked_display") and FAKE_KEY_2 not in str(rotated),
        f"rotated={rotated!r}",
    )

    status, bad_format, _ = owner.post(
        f"/organizations/{org_id}/ai/providers/openai/credential", {"api_key": "not-a-real-key"}
    )
    report.expect_status("an invalid-format key is rejected", status, 400, bad_format)
    report.check("rejection names invalid_key_format", "invalid_key_format" in str(bad_format), f"body={bad_format!r}")

    # --- Scenario 2: Catalog fail-closed default (US2) ---
    status, entry, _ = owner.post(
        f"/organizations/{org_id}/ai/catalog", {"provider": "openai", "model_id": "gpt-4.1", "capabilities": {}}
    )
    report.expect_status("registering a model returns 201", status, 201, entry)
    report.check("a newly registered model defaults to disabled (fail-closed, FR-007)", (entry or {}).get("enabled") is False, f"entry={entry!r}")
    entry_id = (entry or {}).get("id")

    status, effective, _ = owner.get(f"/workspaces/{workspace_id}/ai/effective-catalog")
    report.expect_status("effective catalog returns 200", status, 200, effective)
    effective_ids = {e["id"] for e in (effective or {}).get("entries", [])}
    report.check("a disabled model is absent from the effective catalog", entry_id not in effective_ids, f"effective_ids={effective_ids!r}")

    status, enabled, _ = owner.patch(f"/organizations/{org_id}/ai/catalog/{entry_id}", {"enabled": True})
    report.expect_status("enabling the model returns 200", status, 200, enabled)

    status, effective2, _ = owner.get(f"/workspaces/{workspace_id}/ai/effective-catalog")
    effective_ids2 = {e["id"] for e in (effective2 or {}).get("entries", [])}
    report.check("once enabled, the model appears in the effective catalog", entry_id in effective_ids2, f"effective_ids2={effective_ids2!r}")

    status, _, _ = owner.delete(f"/organizations/{org_id}/ai/providers/openai/credential")
    report.expect_status("removing the provider credential returns 204", status, 204)

    status, effective3, _ = owner.get(f"/workspaces/{workspace_id}/ai/effective-catalog")
    effective_ids3 = {e["id"] for e in (effective3 or {}).get("entries", [])}
    report.check(
        "deleting the credential auto-disables the catalog entry (FR-010)",
        entry_id not in effective_ids3,
        f"effective_ids3={effective_ids3!r}",
    )

    # --- Scenario 3: Workspace override narrow-only (US3) ---
    # Re-provision the credential and re-enable the model so overrides have something to narrow.
    owner.post(f"/organizations/{org_id}/ai/providers/openai/credential", {"api_key": FAKE_KEY_1})
    status, entry2, _ = owner.post(
        f"/organizations/{org_id}/ai/catalog", {"provider": "openai", "model_id": "gpt-4.1-mini", "capabilities": {}}
    )
    entry2_id = (entry2 or {}).get("id")
    owner.patch(f"/organizations/{org_id}/ai/catalog/{entry2_id}", {"enabled": True})

    status, no_permission, _ = owner.put(f"/workspaces/{workspace_id}/ai/overrides/{entry2_id}")
    report.expect_status("narrowing without override permission granted is rejected", status, 403, no_permission)
    report.check("rejection names override_not_permitted", "override_not_permitted" in str(no_permission), f"body={no_permission!r}")

    status, granted, _ = owner.patch(f"/workspaces/{workspace_id}/ai/override-permission", {"permitted": True})
    report.expect_status("granting override permission returns 200", status, 200, granted)

    status, override, _ = owner.put(f"/workspaces/{workspace_id}/ai/overrides/{entry2_id}")
    report.expect_status("narrowing once permitted returns 201", status, 201, override)

    status, this_ws_catalog, _ = owner.get(f"/workspaces/{workspace_id}/ai/effective-catalog")
    ids_this_ws = {e["id"] for e in (this_ws_catalog or {}).get("entries", [])}
    report.check("the narrowed model is absent for this workspace", entry2_id not in ids_this_ws, f"ids_this_ws={ids_this_ws!r}")

    status, other_ws, _ = owner.post("/workspaces", {"organization_id": org_id, "name": "Sibling Workspace"})
    other_ws_id = (other_ws or {}).get("id")
    owner.patch(f"/workspaces/{other_ws_id}/members/{owner_id}", {"role": "OWNER"})
    status, other_ws_catalog, _ = owner.get(f"/workspaces/{other_ws_id}/ai/effective-catalog")
    ids_other_ws = {e["id"] for e in (other_ws_catalog or {}).get("entries", [])}
    report.check(
        "a sibling workspace (not narrowed) still sees the model — narrowing is workspace-scoped",
        entry2_id in ids_other_ws,
        f"ids_other_ws={ids_other_ws!r}",
    )

    return report, {}
