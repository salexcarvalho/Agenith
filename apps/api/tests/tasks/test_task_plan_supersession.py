"""Feature 031 US3 — re-generation safety (T020)."""
from tests.tasks.conftest import setup_board, setup_project
from tests.tasks.test_task_plan_generate import (
    _configure_eligible_model,
    _idea_with_current_spec,
)


class TestPlanSupersession:
    def test_applied_plan_survives_new_generation_and_new_apply_coexists(
        self, client, sent_emails, monkeypatch
    ):
        org, _ws, project = setup_project(client, sent_emails, "ts-hist")
        _configure_eligible_model(client, org["id"])
        idea = _idea_with_current_spec(client, project["id"], monkeypatch)
        board = setup_board(client, project["id"])
        column = board["columns"][0]

        first = client.post(f"/projects/{project['id']}/ideas/{idea['id']}/task-plans").json()
        applied = client.post(
            f"/projects/{project['id']}/task-plans/{first['id']}/apply",
            json={"board_id": board["id"], "column_id": column["id"]},
        ).json()
        first_ids = set(applied["created_task_ids"])

        second = client.post(f"/projects/{project['id']}/ideas/{idea['id']}/task-plans").json()
        assert second["status"] == "proposed"
        # applied history untouched by the new generation (FR-004)
        still = client.get(f"/projects/{project['id']}/task-plans/{first['id']}").json()
        assert still["status"] == "applied"
        assert {e["created_task_id"] for e in still["entries"] if e["created_task_id"]} == first_ids

        applied2 = client.post(
            f"/projects/{project['id']}/task-plans/{second['id']}/apply",
            json={"board_id": board["id"], "column_id": column["id"]},
        ).json()
        # earlier tasks untouched; new tasks coexist (no dedup in this feature)
        assert first_ids.isdisjoint(set(applied2["created_task_ids"]))
