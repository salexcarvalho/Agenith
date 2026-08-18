"""Feature 004 — RBAC, Membership & Invitations.

Mirrors specs/004-rbac-membership-invitations/quickstart.md sections 1-7.
"""
from __future__ import annotations

from check_003_tenancy import new_verified_user
from harness import Report, Session


def _bootstrap(suffix: str, label: str) -> tuple[Session, dict, dict, dict]:
    owner = new_verified_user(suffix, label)
    org = owner.post("/organizations", {"name": "RBAC Org"})[1]
    workspace = owner.get(f"/workspaces?organization_id={org['id']}")[1][0]
    project = owner.post(
        "/projects",
        {"workspace_id": workspace["id"], "name": "RBAC Project", "visibility": "PRIVATE"},
    )[1]
    return owner, org, workspace, project


def _onboard(owner: Session, project_id: str, invitee: Session, role: str) -> str | None:
    """Run the full invitation flow and return the invitation id, or None if it broke."""
    invitee_id = invitee.get("/users/me")[1]["id"]
    status, invitation, _ = owner.post(
        f"/projects/{project_id}/invitations", {"invitee_user_id": invitee_id, "suggested_role": role}
    )
    if status != 201:
        return None
    owner.post(f"/projects/{project_id}/invitations/{invitation['id']}/approve")
    invitee.post(f"/invitations/{invitation['id']}/accept")
    return invitation["id"]


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("004 rbac-membership-invitations")
    owner, org, workspace, project = _bootstrap(suffix, "t4owner")
    org_id, project_id = org["id"], project["id"]
    owner_id = owner.get("/users/me")[1]["id"]

    member = new_verified_user(suffix, "t4member")
    member_id = member.get("/users/me")[1]["id"]

    # --- 2. Propose an invitation (US2) ---
    status, invitation, _ = owner.post(
        f"/projects/{project_id}/invitations",
        {"invitee_user_id": member_id, "suggested_role": "EDITOR"},
    )
    report.expect_status("propose invitation returns 201", status, 201, invitation)
    report.check(
        "invitation starts pending",
        (invitation or {}).get("state") == "pending",
        f"body={invitation!r}",
    )
    invitation_id = (invitation or {}).get("id")

    status, body, _ = owner.post(
        f"/projects/{project_id}/invitations",
        {"invitee_user_id": member_id, "suggested_role": "VIEWER"},
    )
    report.expect_status("duplicate proposal for the same pair is refused", status, 409, body)
    report.check(
        "refusal names invitation_already_pending",
        "invitation_already_pending" in str(body),
        f"body={body!r}",
    )

    # --- 3. Project Manager approves (US3) ---
    status, approved, _ = owner.post(
        f"/projects/{project_id}/invitations/{invitation_id}/approve"
    )
    report.expect_status("approve returns 200", status, 200, approved)
    report.check("state becomes approved", (approved or {}).get("state") == "approved", f"body={approved!r}")

    status, body, _ = member.get(f"/projects/{project_id}")
    report.expect_status("approval alone grants no access (FR-010)", status, 404, body)

    # --- 4. Invitee accepts (US4) ---
    status, accepted, _ = member.post(f"/invitations/{invitation_id}/accept")
    report.expect_status("accept returns 200", status, 200, accepted)
    report.check(
        "accepting provisions the whole membership path",
        (accepted or {}).get("organization_membership_created") is True
        and (accepted or {}).get("workspace_membership_created") is True
        and (accepted or {}).get("role") == "EDITOR",
        f"body={accepted!r}",
    )
    status, body, _ = member.get(f"/projects/{project_id}")
    report.expect_status("invitee now has project access", status, 200, body)
    report.check(
        "invitee joins the organization as MEMBER, never OWNER",
        any(o["id"] == org_id and o["role"] == "MEMBER" for o in (member.get("/organizations")[1] or [])),
        f"organizations={member.get('/organizations')[1]!r}",
    )

    # --- 1. Assign roles (US1) — needs a second member to exist first ---
    status, body, _ = owner.patch(f"/organizations/{org_id}/members/{member_id}", {"role": "ADMIN"})
    report.expect_status("owner promotes a member to ADMIN", status, 200, body)
    status, body, _ = owner.patch(f"/organizations/{org_id}/members/{owner_id}", {"role": "MEMBER"})
    report.expect_status("demoting the sole OWNER is refused", status, 409, body)
    report.check(
        "refusal names the last-owner guard",
        "last_owner" in str(body) or "last_active_owner" in str(body),
        f"body={body!r}",
    )

    # --- 5. Cancel is terminal (US5) ---
    other = new_verified_user(suffix, "t4other")
    other_id = other.get("/users/me")[1]["id"]
    _, second, _ = owner.post(
        f"/projects/{project_id}/invitations",
        {"invitee_user_id": other_id, "suggested_role": "VIEWER"},
    )
    second_id = (second or {}).get("id")
    status, body, _ = owner.post(f"/projects/{project_id}/invitations/{second_id}/cancel")
    report.expect_status("cancel returns 200", status, 200, body)
    status, body, _ = owner.post(f"/projects/{project_id}/invitations/{second_id}/approve")
    report.expect_status("a canceled invitation can no longer be approved", status, 409, body)

    # --- 6. Revoke membership (FR-016, SC-004) ---
    status, body, _ = owner.post(f"/projects/{project_id}/members/{member_id}/revoke")
    report.expect_status("revoke returns 200", status, 200, body)
    status, body, _ = member.get(f"/projects/{project_id}")
    report.expect_status("access is gone on the very next request", status, 404, body)

    # --- 7. Audit trail (FR-017) ---
    status, events, _ = owner.get("/authorization-audit-events")
    report.expect_status("audit listing returns 200", status, 200, events)
    recorded = {
        event.get("event_type")
        for event in (events if isinstance(events, list) else (events or {}).get("events", []))
    }
    for event_type in (
        "invitation_proposed",
        "invitation_approved",
        "invitation_accepted",
        "invitation_canceled",
        "membership_revoked",
        "role_assigned",
    ):
        report.check(f"audit records {event_type}", event_type in recorded, f"recorded={sorted(recorded)}")

    return report, {"org_id": org_id, "workspace_id": workspace["id"], "project_id": project_id}
