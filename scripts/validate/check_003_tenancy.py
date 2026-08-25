"""Feature 003 — Organization, Workspace & Project.

Mirrors specs/003-organization-workspace-project/quickstart.md sections 1-7.
"""
from __future__ import annotations

import time

from harness import Report, Session

PASSWORD = "Str0ng!Pass"


def new_verified_user(suffix: str, label: str) -> Session:
    """Register, verify and log a fresh user in. Verification is read from the API's own
    dev-visible flow via Mailpit in 002; here we reuse that helper indirectly."""
    from check_002_identity import _token_for

    session = Session(label)
    email = f"{label}-{suffix}@example.com"
    status, body, _ = session.post("/auth/register", {"email": email, "password": PASSWORD})
    if status == 429:
        # The registration limiter keys on client IP (5 per 15 minutes) and a single feature
        # can legitimately register more than that (017 alone creates six users). run.py
        # already clears the counters between features; inside one, clear and retry once —
        # the counters are ephemeral and non-authoritative (Constitution X).
        import subprocess

        subprocess.run(
            ["docker", "compose", "exec", "-T", "redis", "sh", "-c",
             "redis-cli --scan --pattern 'auth:*' | xargs -r redis-cli del"],
            capture_output=True, text=True, check=False,
        )
        status, body, _ = session.post("/auth/register", {"email": email, "password": PASSWORD})
    if status != 201:
        raise RuntimeError(f"could not register {email} ({status}: {body!r})")
    token = _token_for(email, "verif")
    if token is None:
        raise RuntimeError(f"no verification email arrived for {email}")
    status, body, _ = session.post("/auth/verify-email", {"token": token})
    if status != 200:
        raise RuntimeError(f"could not verify {email} ({status}: {body!r})")
    status, body, _ = session.post("/auth/login", {"email": email, "password": PASSWORD})
    if status == 403 and "email_not_verified" in str(body):
        # Known product defect, see docs/GAP-ANALYSIS.md G11: `/auth/verify-email` answers
        # `200 {"status": "verified"}` and an immediate login can still be refused as unverified;
        # the same login a fraction of a second later succeeds, and the row is correctly
        # verified. Retried here so one product race does not fail 30 unrelated checks — but
        # loudly, because this is the first thing every new account does.
        print(
            f"  \033[33mWARN\033[0m {email}: login refused as unverified right after a 200 from "
            "/auth/verify-email (docs/GAP-ANALYSIS.md G11) — retrying once"
        )
        time.sleep(0.5)
        status, body, _ = session.post("/auth/login", {"email": email, "password": PASSWORD})
    if status != 200:
        raise RuntimeError(f"could not sign {email} in ({status}: {body!r})")

    # Hand back a session that is provably authenticated. A full run once produced a single
    # `401 not_authenticated` on the first authenticated call of a freshly created user, which
    # neither reproduced in isolation nor on the next full run — an invisible flake in a gate is
    # worse than a loud failure, so prove the cookie works here and retry the sign-in once.
    status, body, _ = session.get("/users/me")
    if status == 401:
        session.post("/auth/login", {"email": email, "password": PASSWORD})
        status, body, _ = session.get("/users/me")
    if status != 200:
        raise RuntimeError(f"{email} signed in but the session does not authenticate ({status}: {body!r})")
    return session


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("003 organization-workspace-project")
    owner = new_verified_user(suffix, "t3owner")

    # --- 1. Bootstrap an organization (US1) ---
    status, org, _ = owner.post("/organizations", {"name": "Quickstart Org"})
    report.expect_status("create organization returns 201", status, 201, org)
    if status != 201:
        return report, {}
    org_id = org["id"]

    status, orgs, _ = owner.get("/organizations")
    report.expect_status("organization listing returns 200", status, 200, orgs)
    listed = next((o for o in (orgs or []) if o["id"] == org_id), None)
    report.check("caller is listed as OWNER", (listed or {}).get("role") == "OWNER", f"listed={listed!r}")

    # --- 2. Manage workspaces (US2) ---
    status, workspaces, _ = owner.get(f"/workspaces?organization_id={org_id}")
    report.expect_status("workspace listing returns 200", status, 200, workspaces)
    report.check(
        "a new organization has exactly one default workspace",
        len(workspaces or []) == 1 and workspaces[0].get("is_default") is True,
        f"workspaces={workspaces!r}",
    )

    status, second, _ = owner.post(
        "/workspaces", {"organization_id": org_id, "name": "Second Workspace"}
    )
    report.expect_status("create workspace returns 201", status, 201, second)
    workspace_id = (second or {}).get("id")

    status, renamed, _ = owner.patch(f"/workspaces/{workspace_id}", {"name": "Renamed Workspace"})
    report.expect_status("rename workspace returns 200", status, 200, renamed)
    report.check(
        "rename is persisted", (renamed or {}).get("name") == "Renamed Workspace", f"body={renamed!r}"
    )

    status, body, _ = owner.post(f"/workspaces/{workspace_id}/archive")
    report.expect_status("archiving an empty workspace succeeds", status, 200, body)

    # --- 3. Archive blocked by active projects (FR-006) ---
    _, busy, _ = owner.post("/workspaces", {"organization_id": org_id, "name": "Has Projects"})
    busy_id = busy["id"]
    owner.post(
        "/projects", {"workspace_id": busy_id, "name": "Active Project", "visibility": "PRIVATE"}
    )
    status, body, _ = owner.post(f"/workspaces/{busy_id}/archive")
    report.expect_status("archiving a workspace with projects is refused", status, 409, body)
    report.check(
        "refusal names workspace_has_active_projects",
        "workspace_has_active_projects" in str(body),
        f"body={body!r}",
    )

    # --- 4. Manage projects and visibility (US3) ---
    status, private_project, _ = owner.post(
        "/projects", {"workspace_id": busy_id, "name": "Private Proj", "visibility": "PRIVATE"}
    )
    report.expect_status("create PRIVATE project returns 201", status, 201, private_project)
    status, shared_project, _ = owner.post(
        "/projects", {"workspace_id": busy_id, "name": "Workspace Proj", "visibility": "WORKSPACE"}
    )
    report.expect_status("create WORKSPACE project returns 201", status, 201, shared_project)
    shared_id = (shared_project or {}).get("id")

    status, updated, _ = owner.patch(f"/projects/{shared_id}", {"visibility": "PRIVATE"})
    report.expect_status("changing visibility returns 200", status, 200, updated)
    report.check(
        "visibility change is persisted",
        (updated or {}).get("visibility") == "PRIVATE",
        f"body={updated!r}",
    )
    owner.patch(f"/projects/{shared_id}", {"visibility": "WORKSPACE"})

    status, read_back, _ = owner.get(f"/projects/{shared_id}")
    report.expect_status("member can read a single project", status, 200, read_back)
    report.check(
        "single read returns the project with is_member true",
        (read_back or {}).get("id") == shared_id and (read_back or {}).get("is_member") is True,
        f"body={read_back!r}",
    )

    # --- 5. Listing-only WORKSPACE visibility ---
    # Becoming an Organization member goes through 004's invitation flow — accepting is what
    # provisions the Organization/Workspace rows — so the peer is onboarded via a throwaway
    # project, then checked against a project they are deliberately not a member of.
    org_peer = new_verified_user(suffix, "t3peer")
    peer_id = _user_id(org_peer)
    _, gateway, _ = owner.post(
        "/projects", {"workspace_id": busy_id, "name": "Gateway", "visibility": "PRIVATE"}
    )
    onboarded = _onboard(owner, gateway["id"], org_peer, peer_id)
    if not onboarded:
        report.skip("listing-only visibility", "could not onboard a second organization member")
    else:
        report.check(
            "invitation flow onboards a second organization member",
            any(o["id"] == org_id for o in (org_peer.get("/organizations")[1] or [])),
            f"organizations={org_peer.get('/organizations')[1]!r}",
        )
        status, listing, _ = org_peer.get(f"/projects/workspaces/{busy_id}/projects")
        report.expect_status("org peer can list workspace projects", status, 200, listing)
        entry = next((p for p in (listing or []) if p["id"] == shared_id), None)
        report.check(
            "WORKSPACE project is listed to a non-member with is_member false",
            entry is not None and entry.get("is_member") is False,
            f"entry={entry!r} listing={listing!r}",
        )
        status, body, _ = org_peer.get(f"/projects/{shared_id}")
        report.expect_status("listing-only project cannot be opened", status, 404, body)

    # --- 6. Tenant isolation / non-enumeration (FR-011, FR-016) ---
    stranger = new_verified_user(suffix, "t3stranger")
    status, body, _ = stranger.get(f"/workspaces?organization_id={org_id}")
    report.expect_status("unrelated user gets 404, not 403, for another org", status, 404, body)
    known_status, known_body, _ = stranger.get(f"/projects/{shared_id}")
    missing_status, missing_body, _ = stranger.get(
        "/projects/00000000-0000-0000-0000-000000000000"
    )
    report.check(
        "an existing foreign project is indistinguishable from a missing one",
        known_status == missing_status == 404 and known_body == missing_body,
        f"existing={known_status}:{known_body!r} missing={missing_status}:{missing_body!r}",
    )

    # --- 7. Switcher and home aggregation (US4) ---
    status, switcher, _ = owner.get("/projects/switcher")
    report.expect_status("switcher returns 200", status, 200, switcher)
    report.check(
        "switcher is membership-scoped",
        {p["id"] for p in (switcher or [])} >= {private_project["id"], shared_id},
        f"switcher={switcher!r}",
    )
    if onboarded:
        report.check(
            "switcher excludes listing-only projects",
            all(p["id"] != shared_id for p in (org_peer.get("/projects/switcher")[1] or [])),
            "a listing-only project appeared in the peer's switcher",
        )

    status, home, _ = owner.get("/projects/home")
    report.expect_status("home returns 200", status, 200, home)
    report.check(
        "home reports the caller has projects",
        (home or {}).get("has_zero_projects") is False and (home or {}).get("projects"),
        f"home={home!r}",
    )

    fresh = new_verified_user(suffix, "t3fresh")
    status, empty_home, _ = fresh.get("/projects/home")
    report.expect_status("home returns 200 for a brand-new user", status, 200, empty_home)
    report.check(
        "a brand-new user gets the guided empty state, not an error",
        (empty_home or {}).get("has_zero_projects") is True
        and (empty_home or {}).get("projects") == [],
        f"home={empty_home!r}",
    )

    return report, {
        "org_id": org_id,
        "workspace_id": busy_id,
        "project_id": private_project["id"],
        "owner": owner,
    }


def _onboard(owner: Session, project_id: str, invitee: Session, invitee_id: str | None) -> bool:
    """Run 004's propose → approve → accept flow, the only path into an Organization."""
    if invitee_id is None:
        return False
    status, invitation, _ = owner.post(
        f"/projects/{project_id}/invitations",
        {"invitee_user_id": invitee_id, "suggested_role": "MEMBER"},
    )
    if status != 201:
        return False
    owner.post(f"/projects/{project_id}/invitations/{invitation['id']}/approve")
    return invitee.post(f"/invitations/{invitation['id']}/accept")[0] == 200


def _user_id(session: Session) -> str | None:
    status, body, _ = session.get("/users/me")
    if status == 200 and isinstance(body, dict):
        return body.get("id") or body.get("user_id")
    return None
