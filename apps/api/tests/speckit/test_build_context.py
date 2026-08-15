from tests.speckit.conftest import (
    create_approved_idea,
    create_draft_idea,
    create_task,
    setup_project,
)


class TestBuildContext:
    def test_assemble_from_approved_ideas_and_tasks(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "assemble")
        idea = create_approved_idea(client, project["id"], "Approved Idea One")
        task = create_task(client, project["id"], "Task One")

        resp = client.post(
            f"/projects/{project['id']}/speckit/contexts",
            json={"idea_ids": [idea["id"]], "task_ids": [task["id"]]},
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert "Approved Idea One" in body["content_snapshot"]
        assert "Task One" in body["content_snapshot"]
        assert body["submitted_for_export"] is False

    def test_non_approved_idea_rejected(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "nonapproved")
        draft_idea = create_draft_idea(client, project["id"], "Still Draft")

        resp = client.post(
            f"/projects/{project['id']}/speckit/contexts", json={"idea_ids": [draft_idea["id"]], "task_ids": []}
        )
        assert resp.status_code == 400
        assert resp.json()["detail"]["error"]["code"] == "content_not_approved"

    def test_context_unaffected_by_later_idea_changes(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "snapshot")
        idea = create_approved_idea(client, project["id"], "Original Title")

        context = client.post(
            f"/projects/{project['id']}/speckit/contexts", json={"idea_ids": [idea["id"]], "task_ids": []}
        ).json()

        client.patch(f"/ideas/{idea['id']}", json={"title": "Changed Title"})

        refetched = client.get(f"/projects/{project['id']}/speckit/contexts/{context['id']}").json()
        assert "Original Title" in refetched["content_snapshot"]
        assert "Changed Title" not in refetched["content_snapshot"]

    def test_amend_after_submission_rejected(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "amend-submitted")
        idea = create_approved_idea(client, project["id"])
        context = client.post(
            f"/projects/{project['id']}/speckit/contexts", json={"idea_ids": [idea["id"]], "task_ids": []}
        ).json()
        client.post(f"/projects/{project['id']}/speckit/contexts/{context['id']}/export")

        client.patch(
            f"/projects/{project['id']}/agents/enablements/specification-reviewer", json={"enabled": True}
        )
        suggestion_resp = client.post(
            f"/projects/{project['id']}/speckit/contexts/{context['id']}/draft-assistance",
            json={"instruction": "polish this"},
        ).json()
        assert "id" in suggestion_resp, suggestion_resp

        resp = client.post(
            f"/projects/{project['id']}/speckit/draft-suggestions/{suggestion_resp['id']}/decide",
            json={"decision": "accept"},
        )
        assert resp.status_code == 400
        assert resp.json()["detail"]["error"]["code"] == "context_already_submitted"
