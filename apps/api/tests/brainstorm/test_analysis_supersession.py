"""Feature 029 US3 — re-run safety and supersession (T027)."""
from tests.brainstorm.conftest import setup_project
from tests.brainstorm.test_trigger_analysis import (
    _add_cards,
    _configure_eligible_model,
    _default_classifier,
    _enable_analyst,
    _mock_openai_classification,
)


class TestSupersession:
    def test_superseded_analysis_cannot_be_applied_or_renamed(self, client, sent_emails, monkeypatch):
        org, _ws, project = setup_project(client, sent_emails, "sup-apply")
        _configure_eligible_model(client, org["id"])
        _enable_analyst(client, project["id"])
        client.put(f"/project/{project['id']}/approvals/policy/INTERNAL_WRITE", json={"autonomy_level": "AUTO"})
        _add_cards(client, project["id"], ["One"])
        _mock_openai_classification(monkeypatch, _default_classifier)

        first = client.post(f"/projects/{project['id']}/brainstorm/analyses").json()
        client.post(f"/projects/{project['id']}/brainstorm/analyses")  # supersedes first

        apply_stale = client.post(
            f"/projects/{project['id']}/brainstorm/analyses/{first['id']}/apply"
        )
        assert apply_stale.status_code == 409
        assert apply_stale.json()["detail"]["error"]["code"] == "analysis_not_applicable"

        group_id = first["groups"][0]["id"]
        rename_stale = client.patch(
            f"/projects/{project['id']}/brainstorm/analyses/{first['id']}/groups/{group_id}",
            json={"name": "x"},
        )
        assert rename_stale.status_code == 409

    def test_new_analysis_after_apply_covers_new_cards_and_applies_nothing(
        self, client, sent_emails, monkeypatch
    ):
        org, _ws, project = setup_project(client, sent_emails, "sup-newcards")
        _configure_eligible_model(client, org["id"])
        _enable_analyst(client, project["id"])
        client.put(f"/project/{project['id']}/approvals/policy/INTERNAL_WRITE", json={"autonomy_level": "AUTO"})
        _add_cards(client, project["id"], ["One"])
        _mock_openai_classification(monkeypatch, _default_classifier)

        first = client.post(f"/projects/{project['id']}/brainstorm/analyses").json()
        client.post(f"/projects/{project['id']}/brainstorm/analyses/{first['id']}/apply")

        _add_cards(client, project["id"], ["Two", "Three"])
        second = client.post(f"/projects/{project['id']}/brainstorm/analyses").json()

        entries = [e for g in second["groups"] for e in g["entries"]]
        assert len(entries) == 3  # whole current board, including the already-laned card
        assert all(e["resolution"] == "pending" for e in entries)  # FR-014: nothing auto-applied

        # an already-laned card only moves on the second apply, not on analysis
        canvas = client.get(f"/projects/{project['id']}/brainstorm/canvas").json()
        laned = [c for c in canvas["cards"] if c["lane_id"] is not None]
        assert len(laned) == 1

    def test_partial_unique_index_rejects_concurrent_running_insert(self, client, sent_emails, monkeypatch, db_engine):
        """FR-020's enforcement point is the schema: two running/proposed rows for one project
        violate the partial unique index even if application guards were bypassed."""
        import uuid as uuidlib

        import pytest
        from sqlalchemy import text
        from sqlalchemy.exc import IntegrityError

        org, _ws, project = setup_project(client, sent_emails, "sup-index")
        _configure_eligible_model(client, org["id"])
        _enable_analyst(client, project["id"])
        _add_cards(client, project["id"], ["One"])
        _mock_openai_classification(monkeypatch, _default_classifier)
        analysis = client.post(f"/projects/{project['id']}/brainstorm/analyses").json()  # proposed

        with db_engine.connect() as conn:
            canvas_id = conn.execute(
                text("SELECT canvas_id FROM brainstorm_analyses WHERE id = :id"),
                {"id": analysis["id"]},
            ).scalar()
            run_id = conn.execute(
                text("SELECT run_id FROM brainstorm_analyses WHERE id = :id"),
                {"id": analysis["id"]},
            ).scalar()
            user_id = conn.execute(
                text("SELECT triggered_by FROM brainstorm_analyses WHERE id = :id"),
                {"id": analysis["id"]},
            ).scalar()
            with pytest.raises(IntegrityError):
                conn.execute(
                    text(
                        "INSERT INTO brainstorm_analyses (id, project_id, canvas_id, run_id, status, triggered_by)"
                        " VALUES (:id, :project_id, :canvas_id, :run_id, 'running', :user_id)"
                    ),
                    {
                        "id": str(uuidlib.uuid4()),
                        "project_id": project["id"],
                        "canvas_id": canvas_id,
                        "run_id": run_id,
                        "user_id": user_id,
                    },
                )
