from tests.integrations.github.conftest import connect_and_link, setup_project_with_task


class TestRepositoryLink:
    def test_link_repository_succeeds(self, client, sent_emails, monkeypatch):
        org, _, project, _task = setup_project_with_task(client, sent_emails, "link")
        link = connect_and_link(client, org["id"], project["id"], monkeypatch)
        assert link["repository_owner"] == "octocat"
        assert link["repository_name"] == "hello-world"

        listed = client.get(f"/projects/{project['id']}/integrations/github/repositories").json()
        assert len(listed) == 1

    def test_draft_and_create_rejected_without_repository_link(self, client, sent_emails):
        _org, _ws, _project, task = setup_project_with_task(client, sent_emails, "nolink")

        draft = client.post(f"/tasks/{task['id']}/integrations/github/draft", json={"title": "T", "body": "B"})
        assert draft.status_code == 400
        assert draft.json()["detail"]["error"]["code"] == "no_repository_linked"

        create = client.post(f"/tasks/{task['id']}/integrations/github/issue", json={"title": "T", "body": "B"})
        assert create.status_code == 400
        assert create.json()["detail"]["error"]["code"] == "no_repository_linked"
