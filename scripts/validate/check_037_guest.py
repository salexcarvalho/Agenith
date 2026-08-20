"""Feature 037 — GUEST role (ADR-0015). Fully live."""
from __future__ import annotations

from check_003_tenancy import new_verified_user
from check_004_rbac import _bootstrap, _onboard
from harness import Report


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("037 guest-scoped-invite")
    owner, _org, _workspace, project = _bootstrap(suffix, "t37owner")
    project_id = project["id"]

    guest = new_verified_user(suffix, "t37guest")
    _onboard(owner, project_id, guest, "GUEST")

    status, canvas, _ = guest.get(f"/projects/{project_id}/brainstorm/canvas")
    report.expect_status("guest reads the brainstorm canvas", status, 200, canvas)

    status, card, _ = guest.post(
        f"/projects/{project_id}/brainstorm/cards",
        {"position_x": 5.0, "position_y": 5.0,
         "idea": {"mode": "new", "title": "Ideia de convidado", "description": "live"}},
    )
    report.expect_status("guest creates a brainstorm card", status, 201, card)

    idea = owner.post(f"/projects/{project_id}/ideas", {"title": "I", "content": "c"})[1]
    status, comment, _ = guest.post(f"/ideas/{idea['id']}/comments", {"body": "de guest"})
    report.expect_status("guest comments an idea", status, 201, comment)

    denials = [
        ("idea create", guest.post(f"/projects/{project_id}/ideas", {"title": "x", "content": "y"})),
        ("board create", guest.post(f"/projects/{project_id}/boards", {"name": "GB"})),
        ("file list", guest.get(f"/projects/{project_id}/files")),
        ("memory read", guest.get(f"/projects/{project_id}/memory")),
        ("approval policy", guest.put(f"/project/{project_id}/approvals/policy/INTERNAL_WRITE", {"autonomy_level": "AUTO"})),
        ("github link", guest.post(f"/projects/{project_id}/integrations/github/repositories", {"repository_owner": "o", "repository_name": "r"})),
    ]
    for label, (status, body, _hdrs) in denials:
        report.check(
            f"guest denied: {label}",
            status in (403, 404),
            f"status={status} body={str(body)[:120]}",
        )

    return report, {}
