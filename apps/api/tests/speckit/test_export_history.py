from tests.speckit.conftest import create_approved_idea, new_client_for, setup_project
from tests.tenancy_conftest_shared import seed_project_membership, user_id_of


def _approve(client, sent_emails, project_id, request_id):
    approver = new_client_for(client, sent_emails, f"speckit-approver-{request_id}@example.com")
    seed_project_membership(user_id_of(approver), project_id, role="MEMBER", approver=True)
    return approver.post(
        f"/projects/{project_id}/approvals/requests/{request_id}/decisions",
        json={"decision": "approve", "rationale": "ok"},
    )


class TestExportHistory:
    def test_multiple_exports_distinguishable(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "history-multi")

        idea1 = create_approved_idea(client, project["id"], "First")
        context1 = client.post(
            f"/projects/{project['id']}/speckit/contexts", json={"idea_ids": [idea1["id"]], "task_ids": []}
        ).json()
        req1 = client.post(f"/projects/{project['id']}/speckit/contexts/{context1['id']}/export").json()
        _approve(client, sent_emails, project["id"], req1["approval_request_id"])
        client.get(f"/projects/{project['id']}/speckit/contexts/{context1['id']}")

        idea2 = create_approved_idea(client, project["id"], "Second")
        context2 = client.post(
            f"/projects/{project['id']}/speckit/contexts", json={"idea_ids": [idea2["id"]], "task_ids": []}
        ).json()
        req2 = client.post(f"/projects/{project['id']}/speckit/contexts/{context2['id']}/export").json()
        _approve(client, sent_emails, project["id"], req2["approval_request_id"])
        client.get(f"/projects/{project['id']}/speckit/contexts/{context2['id']}")

        exports = client.get(f"/projects/{project['id']}/speckit/exports").json()
        assert len(exports) == 2
        assert exports[0]["version_label"] != exports[1]["version_label"]
        assert exports[0]["id"] != exports[1]["id"]

    def test_repeated_retrieval_byte_identical(self, client, sent_emails):
        _, _, project = setup_project(client, sent_emails, "history-identical")
        idea = create_approved_idea(client, project["id"])
        context = client.post(
            f"/projects/{project['id']}/speckit/contexts", json={"idea_ids": [idea["id"]], "task_ids": []}
        ).json()
        req = client.post(f"/projects/{project['id']}/speckit/contexts/{context['id']}/export").json()
        _approve(client, sent_emails, project["id"], req["approval_request_id"])
        client.get(f"/projects/{project['id']}/speckit/contexts/{context['id']}")

        export_id = client.get(f"/projects/{project['id']}/speckit/exports").json()[0]["id"]
        first = client.get(f"/projects/{project['id']}/speckit/exports/{export_id}").json()
        second = client.get(f"/projects/{project['id']}/speckit/exports/{export_id}").json()
        assert first["export_content"] == second["export_content"]
