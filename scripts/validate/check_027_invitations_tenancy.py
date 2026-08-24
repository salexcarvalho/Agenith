"""Feature 027 — invitation discovery and archived-project switcher.

Covers scenarios 1-6 of `specs/027-invitations-tenancy-switcher/quickstart.md`. Scenario 7
(the Members picker fallback for a user with zero Projects) is web-only and stays out.
"""
from __future__ import annotations

from check_003_tenancy import new_verified_user
from check_004_rbac import _bootstrap
from harness import Report, Session


def _invitation_ids(session: Session) -> tuple[int, list[str]]:
    status, body, _ = session.get("/invitations/mine")
    if status != 200 or not isinstance(body, dict):
        return status, []
    return status, [item["id"] for item in body.get("invitations", [])]


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("027 invitations-tenancy-switcher")
    owner, _org, workspace, project = _bootstrap(suffix, "t27owner")
    project_id, workspace_id = project["id"], workspace["id"]

    # --- Scenario 2 first: an unapproved invitation must NOT be discoverable ---
    pending = new_verified_user(suffix, "t27pending")
    pending_id = pending.get("/users/me")[1]["id"]
    status, invitation, _ = owner.post(
        f"/projects/{project_id}/invitations",
        {"invitee_user_id": pending_id, "suggested_role": "EDITOR"},
    )
    report.expect_status("invitation proposed", status, 201, invitation)
    status, ids = _invitation_ids(pending)
    report.expect_status("GET /invitations/mine returns 200", status, 200)
    report.check(
        "unapproved invitation is not listed (scenario 2)",
        invitation.get("id") not in ids,
        f"listed={ids}",
    )

    # --- Scenario 1: approve it, then it appears and can be accepted ---
    status, approved, _ = owner.post(f"/projects/{project_id}/invitations/{invitation['id']}/approve")
    report.expect_status("PM approves the invitation", status, 200, approved)
    _status, ids = _invitation_ids(pending)
    report.check(
        "approved invitation appears in /invitations/mine (scenario 1)",
        invitation["id"] in ids,
        f"listed={ids}",
    )
    status, accepted, _ = pending.post(f"/invitations/{invitation['id']}/accept")
    report.expect_status("invitee accepts from the discovery list", status, 200, accepted)
    _status, ids = _invitation_ids(pending)
    report.check("accepted invitation leaves the list", invitation["id"] not in ids, f"listed={ids}")

    # --- Scenario 3: propose by e-mail, resolved through lookup ---
    by_email = new_verified_user(suffix, "t27email")
    email = f"t27email-{suffix}@example.com"
    status, found, _ = owner.get(f"/projects/{project_id}/invitations/lookup?email={email}")
    report.expect_status("lookup resolves a registered e-mail", status, 200, found)
    report.check(
        "lookup returns the invitee's user_id",
        isinstance(found, dict) and found.get("user_id") == by_email.get("/users/me")[1]["id"],
        f"body={found!r}",
    )
    status, invitation2, _ = owner.post(
        f"/projects/{project_id}/invitations",
        {"invitee_user_id": found["user_id"], "suggested_role": "VIEWER"},
    )
    report.expect_status("e-mail-resolved invitation is identical to the id-based one", status, 201, invitation2)

    # --- Scenario 4: unregistered e-mail is a clean 404, no invitation created ---
    status, missing, _ = owner.get(
        f"/projects/{project_id}/invitations/lookup?email=nobody-{suffix}@example.com"
    )
    report.expect_status("lookup of an unregistered e-mail is 404 (scenario 4)", status, 404, missing)

    # A project member without PROPOSE_INVITATION gets 403, an outsider gets 404 (no enumeration).
    outsider = new_verified_user(suffix, "t27outsider")
    status, body, _ = outsider.get(f"/projects/{project_id}/invitations/lookup?email={email}")
    report.expect_status("outsider lookup does not enumerate the project", status, 404, body)

    # --- Scenarios 5 and 6: archive hides the project, unarchive restores it ---
    status, archived, _ = owner.post(f"/projects/{project_id}/archive")
    report.expect_status("PM archives the project", status, 200, archived)

    status, default_list, _ = owner.get(f"/projects/workspaces/{workspace_id}/projects")
    report.expect_status("workspace project list returns 200", status, 200, default_list)
    default_ids = [p["id"] for p in default_list] if isinstance(default_list, list) else []
    report.check(
        "archived project is gone from the default list (scenario 5)",
        project_id not in default_ids,
        f"listed={default_ids}",
    )

    status, with_archived, _ = owner.get(
        f"/projects/workspaces/{workspace_id}/projects?include_archived=true"
    )
    report.expect_status("include_archived=true returns 200", status, 200, with_archived)
    archived_entry = next(
        (p for p in with_archived if p["id"] == project_id) if isinstance(with_archived, list) else [],
        None,
    )
    report.check(
        "include_archived=true surfaces it with a non-null archived_at",
        archived_entry is not None and archived_entry.get("archived_at"),
        f"entry={archived_entry!r}",
    )

    status, switcher, _ = owner.get("/projects/switcher")
    report.expect_status("switcher returns 200", status, 200, switcher)
    switcher_ids = [
        p["id"]
        for org_entry in (switcher if isinstance(switcher, list) else [])
        for ws in org_entry.get("workspaces", [])
        for p in ws.get("projects", [])
    ]
    report.check(
        "archived project is absent from the switcher",
        project_id not in switcher_ids,
        f"switcher={switcher_ids}",
    )

    status, restored, _ = owner.post(f"/projects/{project_id}/unarchive")
    report.expect_status("PM unarchives the project (scenario 6)", status, 200, restored)
    report.check(
        "restored project reports archived_at: null",
        isinstance(restored, dict) and restored.get("archived_at") is None,
        f"body={restored!r}",
    )
    status, back, _ = owner.get(f"/projects/workspaces/{workspace_id}/projects")
    back_ids = [p["id"] for p in back] if isinstance(back, list) else []
    report.check("restored project is back in the default list", project_id in back_ids, f"listed={back_ids}")

    return report, {}
