"""Feature 009 — Brainstorm Web.

Mirrors specs/009-brainstorm-web/quickstart.md validation scenarios 1-5.
"""
from __future__ import annotations

from check_003_tenancy import new_verified_user
from check_004_rbac import _bootstrap, _onboard
from harness import Report


def run(suffix: str) -> tuple[Report, dict]:
    report = Report("009 brainstorm-web")
    owner, _org, _workspace, project = _bootstrap(suffix, "t9owner")
    project_id = project["id"]

    # --- Scenario 1: Create and position a card (US1) ---
    status, canvas, _ = owner.get(f"/projects/{project_id}/brainstorm/canvas")
    report.expect_status("GET canvas auto-creates an empty canvas", status, 200, canvas)
    report.check(
        "a fresh canvas has no cards/edges",
        (canvas or {}).get("cards") == [] and (canvas or {}).get("edges") == [],
        f"canvas={canvas!r}",
    )

    status, idea, _ = owner.post(f"/projects/{project_id}/ideas", {"title": "Dark mode"})
    idea_id = (idea or {}).get("id")

    status, card, _ = owner.post(
        f"/projects/{project_id}/brainstorm/cards",
        {"position_x": 100, "position_y": 100, "idea": {"mode": "existing", "idea_id": idea_id}},
    )
    report.expect_status("create card from an existing idea returns 201", status, 201, card)
    card_id = (card or {}).get("id")
    report.check("card is linked to the idea", (card or {}).get("idea_id") == idea_id, f"card={card!r}")

    other_owner, _o2, _w2, other_project = _bootstrap(suffix, "t9otherowner")
    status, other_idea, _ = other_owner.post(
        f"/projects/{other_project['id']}/ideas", {"title": "Other project idea"}
    )
    other_idea_id = (other_idea or {}).get("id")
    status, cross_card, _ = owner.post(
        f"/projects/{project_id}/brainstorm/cards",
        {"position_x": 0, "position_y": 0, "idea": {"mode": "existing", "idea_id": other_idea_id}},
    )
    report.expect_status("linking a card to another project's idea is rejected", status, 400, cross_card)
    report.check("rejection names cross_project_idea_link", "cross_project_idea_link" in str(cross_card), f"body={cross_card!r}")

    status, moved, _ = owner.patch(
        f"/projects/{project_id}/brainstorm/cards/{card_id}", {"position_x": 250, "position_y": 300}
    )
    report.expect_status("moving a card returns 200", status, 200, moved)
    report.check(
        "position is updated", (moved or {}).get("position_x") == 250 and (moved or {}).get("position_y") == 300,
        f"moved={moved!r}",
    )

    # --- Scenario 2: Edges (US2) ---
    status, idea2, _ = owner.post(f"/projects/{project_id}/ideas", {"title": "Second idea"})
    idea2_id = (idea2 or {}).get("id")
    status, card2, _ = owner.post(
        f"/projects/{project_id}/brainstorm/cards",
        {"position_x": 400, "position_y": 100, "idea": {"mode": "existing", "idea_id": idea2_id}},
    )
    card2_id = (card2 or {}).get("id")

    status, edge, _ = owner.post(
        f"/projects/{project_id}/brainstorm/edges", {"from_card_id": card_id, "to_card_id": card2_id}
    )
    report.expect_status("create edge returns 201", status, 201, edge)
    edge_id = (edge or {}).get("id")

    status, other_card, _ = other_owner.post(
        f"/projects/{other_project['id']}/brainstorm/cards",
        {"position_x": 0, "position_y": 0, "idea": {"mode": "new", "title": "Other project card"}},
    )
    other_card_id = (other_card or {}).get("id")
    status, cross_edge, _ = owner.post(
        f"/projects/{project_id}/brainstorm/edges", {"from_card_id": card_id, "to_card_id": other_card_id}
    )
    report.expect_status("an edge to another project's card is rejected", status, 400, cross_edge)
    report.check("rejection names cross_project_edge", "cross_project_edge" in str(cross_edge), f"body={cross_edge!r}")

    status, _, _ = owner.delete(f"/projects/{project_id}/brainstorm/edges/{edge_id}")
    report.expect_status("delete edge returns 204", status, 204)

    status, canvas_after_delete, _ = owner.get(f"/projects/{project_id}/brainstorm/canvas")
    edge_ids = {e["id"] for e in (canvas_after_delete or {}).get("edges", [])}
    report.check("deleted edge is absent from the canvas", edge_id not in edge_ids, f"edge_ids={edge_ids!r}")

    # --- Scenario 3: Layout persistence across members (US4) ---
    member_b = new_verified_user(suffix, "t9memberb")
    onboarded = _onboard(owner, project_id, member_b, "EDITOR")
    report.check("member B was successfully onboarded onto the project", onboarded is not None, f"onboarded={onboarded!r}")

    status, canvas_as_b, _ = member_b.get(f"/projects/{project_id}/brainstorm/canvas")
    report.expect_status("member B reads the same canvas", status, 200, canvas_as_b)
    positions_a = {c["id"]: (c["position_x"], c["position_y"]) for c in (canvas_after_delete or {}).get("cards", [])}
    positions_b = {c["id"]: (c["position_x"], c["position_y"]) for c in (canvas_as_b or {}).get("cards", [])}
    report.check(
        "member B sees identical card positions to what member A (owner) arranged",
        positions_a == positions_b,
        f"positions_a={positions_a!r} positions_b={positions_b!r}",
    )

    # --- Scenario 4: Filters (US3) ---
    status, filtered, _ = owner.get(f"/projects/{project_id}/brainstorm/canvas?idea_state=DRAFT")
    report.expect_status("filtering canvas by idea_state returns 200", status, 200, filtered)
    report.check(
        "only DRAFT-state cards are returned",
        all(c["idea_state"] == "DRAFT" for c in (filtered or {}).get("cards", [])),
        f"filtered_cards={(filtered or {}).get('cards')!r}",
    )
    status, filtered_none, _ = owner.get(f"/projects/{project_id}/brainstorm/canvas?idea_state=APPROVED")
    report.check(
        "a lifecycle state with no matching cards returns an empty list, not an error",
        status == 200 and (filtered_none or {}).get("cards") == [],
        f"status={status} body={filtered_none!r}",
    )

    # --- Scenario 5: Tenant isolation ---
    outsider = new_verified_user(suffix, "t9outsider")
    status, outsider_canvas, _ = outsider.get(f"/projects/{project_id}/brainstorm/canvas")
    report.expect_status(
        "an unrelated user gets 404, not 403, reading the canvas", status, 404, outsider_canvas
    )

    return report, {}
