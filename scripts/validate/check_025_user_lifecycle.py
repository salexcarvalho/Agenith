"""Feature 025 — account lifecycle: self-deactivation, owner protection, deletion.

Covers scenarios 1, 2, 4 and 5 of `specs/025-user-lifecycle/quickstart.md`. Scenario 3
(the concurrency guard) is a race that belongs in the unit suite
(`apps/api/tests/identity/test_account_lifecycle.py`), not in a sequential HTTP replay, and
the quickstart's direct-DB assertions are expressed here as their observable API behavior:
an account that stays inactive is one that still cannot log in.
"""
from __future__ import annotations

from check_003_tenancy import PASSWORD, new_verified_user
from check_004_rbac import _bootstrap, _onboard
from harness import Report, Session


def _login(email: str) -> tuple[int, object]:
    probe = Session(f"login:{email}")
    status, body, _ = probe.post("/auth/login", {"email": email, "password": PASSWORD})
    return status, body


def _error_code(body: object) -> str | None:
    if isinstance(body, dict):
        detail = body.get("detail", body)
        if isinstance(detail, dict):
            return (detail.get("error") or {}).get("code")
    return None


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("025 user-lifecycle")

    # --- Scenario 1: self-deactivation and self-reactivation ---
    user = new_verified_user(suffix, "t25self")
    email = f"t25self-{suffix}@example.com"
    status, body, _ = user.post("/auth/account/deactivate")
    report.expect_status("self-deactivation returns 204", status, 204, body)

    status, body, _ = user.get("/users/me")
    report.expect_status("the deactivated session no longer authenticates", status, 401, body)

    status, body = _login(email)
    report.expect_status("login of a deactivated account is rejected", status, 401, body)
    report.check(
        "rejection is account_deactivated, not invalid_credentials",
        _error_code(body) == "account_deactivated",
        f"code={_error_code(body)!r} body={body!r}",
    )

    anon = Session("t25anon")
    status, body, _ = anon.post("/auth/account/reactivate", {"email": email})
    report.expect_status("self-reactivation returns 204", status, 204, body)
    status, body = _login(email)
    report.expect_status("the reactivated account can log in again", status, 200, body)

    # Anti-enumeration: reactivating an address that has no account looks identical.
    status, body, _ = anon.post(
        "/auth/account/reactivate", {"email": f"t25ghost-{suffix}@example.com"}
    )
    report.expect_status("reactivating an unknown e-mail does not enumerate", status, 204, body)

    # --- Scenario 2: the last active OWNER cannot deactivate ---
    owner, org, _workspace, project = _bootstrap(suffix, "t25owner")
    org_id, project_id = org["id"], project["id"]
    status, body, _ = owner.post("/auth/account/deactivate")
    report.expect_status("sole OWNER deactivation is blocked with 409", status, 409, body)
    report.check(
        "conflict names last_active_owner and the organization",
        _error_code(body) == "last_active_owner"
        and org_id in ((body.get("detail", body) or {}).get("error", {}).get("organization_ids") or []),
        f"body={body!r}",
    )

    # There is no direct "add organization member" route by design: Organization membership is
    # provisioned by accepting a Project invitation (feature 004, FR-013). Promote afterwards.
    successor = new_verified_user(suffix, "t25successor")
    successor_id = successor.get("/users/me")[1]["id"]
    report.check(
        "successor joins the organization through the invitation flow",
        _onboard(owner, project_id, successor, "EDITOR") is not None,
        "invitation flow did not complete",
    )
    status, body, _ = owner.patch(
        f"/organizations/{org_id}/members/{successor_id}", {"role": "ADMIN"}
    )
    report.expect_status("successor promoted to organization ADMIN", status, (200, 204), body)

    status, body, _ = owner.post(
        f"/organizations/{org_id}/ownership-transfer", {"to_user_id": successor_id}
    )
    report.expect_status("ownership transfer returns 204", status, 204, body)

    status, members, _ = successor.get(f"/organizations/{org_id}/members")
    entries = members.get("members", []) if isinstance(members, dict) else []
    roles = {m["user_id"]: m["role"] for m in entries}
    report.check(
        "successor is OWNER and the former owner became ADMIN",
        roles.get(successor_id) == "OWNER"
        and roles.get(owner.get("/users/me")[1]["id"]) == "ADMIN",
        f"roles={roles}",
    )

    # Onboard the scenario-5 member while `owner` is still the Project Manager: approving an
    # invitation needs that capability, and `owner` is about to deactivate.
    managed = new_verified_user(suffix, "t25managed")
    managed_id = managed.get("/users/me")[1]["id"]
    managed_email = f"t25managed-{suffix}@example.com"
    report.check(
        "managed member joins through the invitation flow",
        _onboard(owner, project_id, managed, "VIEWER") is not None,
        "invitation flow did not complete",
    )

    status, body, _ = owner.post("/auth/account/deactivate")
    report.expect_status("the former owner can now deactivate", status, 204, body)

    # --- Scenario 5: an administrative deactivation survives self-reactivation ---

    status, body, _ = successor.post(f"/organizations/{org_id}/members/{managed_id}/deactivate")
    report.expect_status("ADMIN deactivates the member", status, 204, body)
    status, body = _login(managed_email)
    report.expect_status("the administratively deactivated member cannot log in", status, 401, body)

    status, body, _ = anon.post("/auth/account/reactivate", {"email": managed_email})
    report.expect_status("self-reactivation still answers 204 (anti-enumeration)", status, 204, body)
    status, body = _login(managed_email)
    report.check(
        "self-reactivation did NOT reverse the administrative deactivation (FR-007)",
        status == 401 and _error_code(body) == "account_deactivated",
        f"status={status} code={_error_code(body)!r}",
    )

    status, body, _ = successor.post(f"/organizations/{org_id}/members/{managed_id}/reactivate")
    report.expect_status("only the ADMIN can reverse it", status, 204, body)
    status, body = _login(managed_email)
    report.expect_status("the member can log in after the administrative reactivation", status, 200, body)

    # --- Scenario 4: deletion anonymizes and is irreversible ---
    doomed = new_verified_user(suffix, "t25doomed")
    doomed_email = f"t25doomed-{suffix}@example.com"
    status, body, _ = doomed.post("/auth/account/delete", {"confirmation": "DELETE"})
    report.expect_status("account deletion returns 204", status, 204, body)

    status, body = _login(doomed_email)
    report.expect_status("the deleted account cannot log in", status, 401, body)

    status, body, _ = anon.post("/auth/account/reactivate", {"email": doomed_email})
    report.expect_status("reactivating a deleted account answers 204", status, 204, body)
    status, body = _login(doomed_email)
    report.check(
        "deletion is irreversible — reactivation did not bring it back",
        status == 401,
        f"status={status} body={body!r}",
    )

    return report, {}
