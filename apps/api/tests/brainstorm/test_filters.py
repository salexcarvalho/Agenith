"""Idea-state filter tests (feature 009, US3: T040, FR-010).

Filtering hides non-matching cards without deleting/altering their underlying data.
"""
from tests.brainstorm.conftest import setup_project


class TestFilters:
    def test_filter_by_idea_state_returns_only_matching_cards(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "a")

        draft_card = client.post(
            f"/projects/{project['id']}/brainstorm/cards",
            json={"position_x": 0, "position_y": 0, "idea": {"mode": "new", "title": "Still draft"}},
        ).json()
        approved_card = client.post(
            f"/projects/{project['id']}/brainstorm/cards",
            json={"position_x": 1, "position_y": 1, "idea": {"mode": "new", "title": "Will approve"}},
        ).json()

        idea_id = approved_card["idea_id"]
        client.post(f"/ideas/{idea_id}/transition", json={"to_state": "PROPOSED"})
        client.post(f"/ideas/{idea_id}/transition", json={"to_state": "IN_REVIEW"})
        client.post(f"/ideas/{idea_id}/transition", json={"to_state": "APPROVED"})

        filtered = client.get(
            f"/projects/{project['id']}/brainstorm/canvas", params={"idea_state": "APPROVED"}
        ).json()
        filtered_ids = [c["id"] for c in filtered["cards"]]
        assert approved_card["id"] in filtered_ids
        assert draft_card["id"] not in filtered_ids

        # Clearing the filter restores all cards; the draft card's data is untouched.
        unfiltered = client.get(f"/projects/{project['id']}/brainstorm/canvas").json()
        unfiltered_ids = {c["id"]: c for c in unfiltered["cards"]}
        assert draft_card["id"] in unfiltered_ids
        assert unfiltered_ids[draft_card["id"]]["idea_state"] == "DRAFT"
