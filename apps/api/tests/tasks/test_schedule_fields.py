"""Feature 034 — additive schedule fields (T005/T006)."""
from tests.tasks.conftest import setup_project_with_board


def _create_task(client, board, title="Scheduled"):
    return client.post(
        f"/boards/{board['id']}/tasks",
        json={"column_id": board["columns"][0]["id"], "title": title},
    ).json()


class TestScheduleFields:
    def test_defaults_are_empty(self, client, sent_emails):
        _, _, _, board = setup_project_with_board(client, sent_emails, "sched-default")
        task = _create_task(client, board)
        assert (task["start_date"], task["estimate_days"]) == (None, None)
        assert (task["milestone"], task["progress"]) == (False, 0)

    def test_patch_and_read_all_fields(self, client, sent_emails):
        _, _, _, board = setup_project_with_board(client, sent_emails, "sched-patch")
        task = _create_task(client, board)
        resp = client.patch(f"/tasks/{task['id']}", json={
            "start_date": "2026-09-01", "due_date": "2026-09-10",
            "estimate_days": 3.5, "milestone": True, "progress": 40,
        })
        assert resp.status_code == 200, resp.text
        detail = client.get(f"/tasks/{task['id']}").json()
        assert detail["start_date"] == "2026-09-01"
        assert detail["due_date"] == "2026-09-10"
        assert detail["estimate_days"] == 3.5
        assert detail["milestone"] is True
        assert detail["progress"] == 40

    def test_start_after_due_rejected_both_directions(self, client, sent_emails):
        _, _, _, board = setup_project_with_board(client, sent_emails, "sched-invalid")
        task = _create_task(client, board)
        both = client.patch(f"/tasks/{task['id']}", json={
            "start_date": "2026-09-10", "due_date": "2026-09-01",
        })
        assert both.status_code == 400
        assert both.json()["detail"]["error"]["code"] == "invalid_schedule"

        assert client.patch(f"/tasks/{task['id']}", json={"due_date": "2026-09-10"}).status_code == 200
        start_only = client.patch(f"/tasks/{task['id']}", json={"start_date": "2026-09-11"})
        assert start_only.status_code == 400

        assert client.patch(f"/tasks/{task['id']}", json={"start_date": "2026-09-05"}).status_code == 200
        due_only = client.patch(f"/tasks/{task['id']}", json={"due_date": "2026-09-04"})
        assert due_only.status_code == 400

    def test_milestone_may_have_equal_dates_and_null_clears(self, client, sent_emails):
        _, _, _, board = setup_project_with_board(client, sent_emails, "sched-clear")
        task = _create_task(client, board)
        same_day = client.patch(f"/tasks/{task['id']}", json={
            "start_date": "2026-09-01", "due_date": "2026-09-01", "milestone": True,
        })
        assert same_day.status_code == 200
        cleared = client.patch(f"/tasks/{task['id']}", json={"start_date": None, "estimate_days": None})
        assert cleared.status_code == 200
        detail = client.get(f"/tasks/{task['id']}").json()
        assert detail["start_date"] is None and detail["estimate_days"] is None

    def test_progress_bounds_and_estimate_positive(self, client, sent_emails):
        _, _, _, board = setup_project_with_board(client, sent_emails, "sched-bounds")
        task = _create_task(client, board)
        assert client.patch(f"/tasks/{task['id']}", json={"progress": 101}).status_code == 422
        assert client.patch(f"/tasks/{task['id']}", json={"progress": -1}).status_code == 422
        zero = client.patch(f"/tasks/{task['id']}", json={"estimate_days": 0})
        assert zero.status_code == 400
        assert zero.json()["detail"]["error"]["code"] == "invalid_schedule"

    def test_moving_task_does_not_change_progress(self, client, sent_emails):
        _, _, _, board = setup_project_with_board(client, sent_emails, "sched-nomove")
        task = _create_task(client, board)
        client.patch(f"/tasks/{task['id']}", json={"progress": 30})
        last = max(board["columns"], key=lambda c: c["position"])
        moved = client.post(f"/tasks/{task['id']}/move", json={"column_id": last["id"], "position": "zz"})
        assert moved.status_code == 200, moved.text
        assert client.get(f"/tasks/{task['id']}").json()["progress"] == 30
