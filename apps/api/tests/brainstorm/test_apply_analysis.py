"""Feature 029 US2 — apply materializes lanes/assignments as the human's action (T022)."""
from tests.brainstorm.conftest import setup_project
from tests.brainstorm.test_trigger_analysis import (
    _add_cards,
    _configure_eligible_model,
    _default_classifier,
    _enable_analyst,
    _mock_openai_classification,
)


def _allow_internal_writes(client, project_id: str) -> None:
    """013's fail-closed default puts INTERNAL_WRITE behind HUMAN_REQUIRED; the happy-path
    tests configure AUTO explicitly, and the policy tests exercise the default."""
    response = client.put(
        f"/project/{project_id}/approvals/policy/INTERNAL_WRITE", json={"autonomy_level": "AUTO"}
    )
    assert response.status_code == 200, response.text


def _analysis_for(client, sent_emails, monkeypatch, suffix, titles, classifier=_default_classifier):
    org, _ws, project = setup_project(client, sent_emails, suffix)
    _configure_eligible_model(client, org["id"])
    _enable_analyst(client, project["id"])
    _allow_internal_writes(client, project["id"])
    _add_cards(client, project["id"], titles)
    _mock_openai_classification(monkeypatch, classifier)
    analysis = client.post(f"/projects/{project['id']}/brainstorm/analyses").json()
    return project, analysis


def _entries(analysis):
    return [e for g in analysis["groups"] for e in g["entries"]]


class TestApplyAnalysis:
    def test_full_apply_creates_lanes_and_assigns_every_card(self, client, sent_emails, monkeypatch):
        project, analysis = _analysis_for(
            client, sent_emails, monkeypatch, "ap-full", ["One", "Two", "Three"]
        )

        response = client.post(
            f"/projects/{project['id']}/brainstorm/analyses/{analysis['id']}/apply"
        )
        assert response.status_code == 200, response.text
        result = response.json()
        assert len(result["applied"]) == 3 and result["skipped"] == []
        assert result["analysis"]["status"] == "applied"
        me = client.get("/users/me").json()
        assert result["analysis"]["applied_by"] == me["id"]

        canvas = client.get(f"/projects/{project['id']}/brainstorm/canvas").json()
        lane_names = sorted(lane["name"] for lane in canvas["lanes"])
        # only groups that received cards materialize
        assert set(lane_names) <= {"Viable", "Needs analysis", "Not viable"}
        assert all(card["lane_id"] is not None for card in canvas["cards"])

    def test_partial_apply_moves_only_accepted_cards(self, client, sent_emails, monkeypatch):
        project, analysis = _analysis_for(client, sent_emails, monkeypatch, "ap-part", ["One", "Two"])
        entries = _entries(analysis)

        response = client.post(
            f"/projects/{project['id']}/brainstorm/analyses/{analysis['id']}/apply",
            json={"entries": [
                {"entry_id": entries[0]["id"], "resolution": "accepted"},
                {"entry_id": entries[1]["id"], "resolution": "rejected"},
            ]},
        )
        assert response.status_code == 200, response.text
        result = response.json()
        assert len(result["applied"]) == 1 and len(result["rejected"]) == 1

        canvas = client.get(f"/projects/{project['id']}/brainstorm/canvas").json()
        laned = [c for c in canvas["cards"] if c["lane_id"] is not None]
        assert len(laned) == 1
        assert laned[0]["id"] == entries[0]["card_id"]

    def test_rename_then_apply_creates_lane_with_edited_name(self, client, sent_emails, monkeypatch):
        def all_viable(card_ids):
            return [{"card_id": c, "group": "Viable", "justification": "yes"} for c in card_ids]

        project, analysis = _analysis_for(client, sent_emails, monkeypatch, "ap-ren", ["One"], all_viable)
        viable = next(g for g in analysis["groups"] if g["name"] == "Viable")
        client.patch(
            f"/projects/{project['id']}/brainstorm/analyses/{analysis['id']}/groups/{viable['id']}",
            json={"name": "Prontas"},
        )

        client.post(f"/projects/{project['id']}/brainstorm/analyses/{analysis['id']}/apply")
        canvas = client.get(f"/projects/{project['id']}/brainstorm/canvas").json()
        assert [lane["name"] for lane in canvas["lanes"]] == ["Prontas"]

    def test_group_matching_existing_lane_reuses_it_case_insensitively(
        self, client, sent_emails, monkeypatch
    ):
        def all_viable(card_ids):
            return [{"card_id": c, "group": "Viable", "justification": "yes"} for c in card_ids]

        project, analysis = _analysis_for(client, sent_emails, monkeypatch, "ap-reuse", ["One"], all_viable)
        # pre-existing lane with different casing
        client.post(f"/projects/{project['id']}/brainstorm/lanes", json={"name": "VIABLE"})

        client.post(f"/projects/{project['id']}/brainstorm/analyses/{analysis['id']}/apply")
        canvas = client.get(f"/projects/{project['id']}/brainstorm/canvas").json()
        assert len(canvas["lanes"]) == 1  # FR-011: reuse, no duplicate
        assert canvas["cards"][0]["lane_id"] == canvas["lanes"][0]["id"]

    def test_deleted_card_is_skipped_and_the_rest_applies(self, client, sent_emails, monkeypatch):
        project, analysis = _analysis_for(client, sent_emails, monkeypatch, "ap-skip", ["One", "Two"])
        victim = _entries(analysis)[0]
        client.delete(f"/projects/{project['id']}/brainstorm/cards/{victim['card_id']}")

        response = client.post(
            f"/projects/{project['id']}/brainstorm/analyses/{analysis['id']}/apply"
        )
        result = response.json()
        assert victim["id"] in result["skipped"]
        assert len(result["applied"]) == 1
        assert result["analysis"]["status"] == "applied"

    def test_dismiss_rejects_everything_and_applies_nothing(self, client, sent_emails, monkeypatch):
        project, analysis = _analysis_for(client, sent_emails, monkeypatch, "ap-dis", ["One", "Two"])

        response = client.post(
            f"/projects/{project['id']}/brainstorm/analyses/{analysis['id']}/dismiss"
        )
        assert response.status_code == 200
        assert response.json()["status"] == "dismissed"
        canvas = client.get(f"/projects/{project['id']}/brainstorm/canvas").json()
        assert canvas["lanes"] == []
        # a dismissed analysis cannot be applied afterwards
        after = client.post(f"/projects/{project['id']}/brainstorm/analyses/{analysis['id']}/apply")
        assert after.status_code == 409
