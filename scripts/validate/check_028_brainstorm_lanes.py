"""Feature 028 — Brainstorm Workspace (lanes).

Mirrors specs/028-brainstorm-workspace/quickstart.md manual scenarios 1-9 and 11: lanes as
manual structure over the canvas — create/rename/reorder/delete, card assignment round-trips,
the lane_has_cards guard, and the VIEWER capability boundary.
"""
from __future__ import annotations

from check_003_tenancy import new_verified_user
from check_004_rbac import _bootstrap, _onboard
from harness import Report


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("028 brainstorm-workspace")
    owner, _org, _workspace, project = _bootstrap(suffix, "t28owner")
    project_id = project["id"]

    # --- Scenario 1: a fresh canvas has no lanes; cards live unassigned ---
    status, canvas, _ = owner.get(f"/projects/{project_id}/brainstorm/canvas")
    report.expect_status("GET canvas returns 200", status, 200, canvas)
    report.check("a fresh canvas has no lanes", (canvas or {}).get("lanes") == [], f"canvas={canvas!r}")

    status, idea, _ = owner.post(f"/projects/{project_id}/ideas", {"title": "Lane me"})
    status, card, _ = owner.post(
        f"/projects/{project_id}/brainstorm/cards",
        {"position_x": 10, "position_y": 10, "idea": {"mode": "existing", "idea_id": (idea or {}).get("id")}},
    )
    report.expect_status("create card returns 201", status, 201, card)
    card_id = (card or {}).get("id")
    report.check("a card starts unassigned (lane_id is null)", (card or {}).get("lane_id") is None, f"card={card!r}")

    # --- Scenario 2: create a lane ---
    status, lane1, _ = owner.post(f"/projects/{project_id}/brainstorm/lanes", {"name": "Ready to plan"})
    report.expect_status("create lane returns 201", status, 201, lane1)
    lane1_id = (lane1 or {}).get("id")

    # --- Scenarios 3-5: assign, move between lanes, unassign ---
    status, assigned, _ = owner.patch(
        f"/projects/{project_id}/brainstorm/cards/{card_id}/lane", {"lane_id": lane1_id}
    )
    report.expect_status("assigning the card to the lane returns 200", status, 200, assigned)
    report.check("the card now carries the lane id", (assigned or {}).get("lane_id") == lane1_id, f"assigned={assigned!r}")

    status, lane2, _ = owner.post(f"/projects/{project_id}/brainstorm/lanes", {"name": "Needs research"})
    lane2_id = (lane2 or {}).get("id")
    status, moved, _ = owner.patch(
        f"/projects/{project_id}/brainstorm/cards/{card_id}/lane", {"lane_id": lane2_id}
    )
    report.check(
        "moving the card leaves it only in the most recent lane",
        (moved or {}).get("lane_id") == lane2_id,
        f"moved={moved!r}",
    )

    status, unassigned, _ = owner.patch(f"/projects/{project_id}/brainstorm/cards/{card_id}/lane", {"lane_id": None})
    report.expect_status("unassigning returns 200", status, 200, unassigned)
    report.check("the card returns to unassigned", (unassigned or {}).get("lane_id") is None, f"unassigned={unassigned!r}")

    # --- Scenarios 6-7: rename and reorder persist ---
    status, renamed, _ = owner.patch(f"/projects/{project_id}/brainstorm/lanes/{lane1_id}", {"name": "Plan next"})
    report.expect_status("renaming a lane returns 200", status, 200, renamed)
    report.check("the new name is returned", (renamed or {}).get("name") == "Plan next", f"renamed={renamed!r}")

    status, canvas2, _ = owner.get(f"/projects/{project_id}/brainstorm/canvas")
    lanes_now = (canvas2 or {}).get("lanes") or []
    report.check(
        "the canvas lists both lanes with the rename applied",
        sorted(lane.get("name") for lane in lanes_now) == ["Needs research", "Plan next"],
        f"lanes={lanes_now!r}",
    )

    if len(lanes_now) == 2:
        first, second = lanes_now[0], lanes_now[1]
        status, reordered, _ = owner.patch(
            f"/projects/{project_id}/brainstorm/lanes/{first['id']}", {"position": second["position"] + "V"}
        )
        report.expect_status("reordering a lane returns 200", status, 200, reordered)
        status, canvas3, _ = owner.get(f"/projects/{project_id}/brainstorm/canvas")
        order_after = [lane["id"] for lane in ((canvas3 or {}).get("lanes") or [])]
        report.check(
            "the new order persists on reload",
            order_after and order_after[0] == second["id"],
            f"order_after={order_after!r}",
        )

    # --- Scenarios 8-9: delete guard, then delete empty ---
    status, back, _ = owner.patch(f"/projects/{project_id}/brainstorm/cards/{card_id}/lane", {"lane_id": lane2_id})
    status, body, _ = owner.delete(f"/projects/{project_id}/brainstorm/lanes/{lane2_id}")
    report.expect_status("deleting a lane that still holds a card is blocked", status, 409, body)
    report.check(
        "the block names lane_has_cards",
        "lane_has_cards" in str(body),
        f"body={body!r}",
    )

    owner.patch(f"/projects/{project_id}/brainstorm/cards/{card_id}/lane", {"lane_id": None})
    status, body, _ = owner.delete(f"/projects/{project_id}/brainstorm/lanes/{lane2_id}")
    report.expect_status("deleting the now-empty lane returns 204", status, 204, body)

    # --- Scenario 11: a VIEWER sees lanes but cannot manage them ---
    viewer = new_verified_user(suffix, "t28viewer")
    _onboard(owner, project_id, viewer, "VIEWER")

    status, viewer_canvas, _ = viewer.get(f"/projects/{project_id}/brainstorm/canvas")
    report.expect_status("a VIEWER can read the canvas with lanes", status, 200, viewer_canvas)
    status, body, _ = viewer.post(f"/projects/{project_id}/brainstorm/lanes", {"name": "should not exist"})
    report.check(
        "a VIEWER cannot create a lane (denied, not allowed)",
        status in (403, 404),
        f"status={status} body={body!r}",
    )
    status, body, _ = viewer.patch(
        f"/projects/{project_id}/brainstorm/cards/{card_id}/lane", {"lane_id": lane1_id}
    )
    report.check(
        "a VIEWER cannot assign a card to a lane",
        status in (403, 404),
        f"status={status} body={body!r}",
    )

    return report, {}
