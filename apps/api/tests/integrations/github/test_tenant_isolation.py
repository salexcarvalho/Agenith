from tests.integrations.github.conftest import (
    new_client_for,
    setup_project,
    setup_project_with_task,
)


class TestTenantIsolation:
    def test_non_member_connection_access_denied(self, client, sent_emails):
        org, _, _project = setup_project(client, sent_emails, "tenant-conn")
        outsider = new_client_for(client, sent_emails, "gh-outsider1@example.com")
        resp = outsider.post(
            f"/organizations/{org['id']}/integrations/github/connection", json={"access_token": "tok"}
        )
        assert resp.status_code == 404

    def test_non_member_repository_link_access_denied(self, client, sent_emails):
        _org, _, project = setup_project(client, sent_emails, "tenant-link")
        outsider = new_client_for(client, sent_emails, "gh-outsider2@example.com")
        resp = outsider.get(f"/projects/{project['id']}/integrations/github/repositories")
        assert resp.status_code == 404

    def test_non_member_issue_access_denied(self, client, sent_emails):
        _org, _, _project, task = setup_project_with_task(client, sent_emails, "tenant-issue")
        outsider = new_client_for(client, sent_emails, "gh-outsider3@example.com")
        resp = outsider.get(f"/tasks/{task['id']}/integrations/github/issue")
        assert resp.status_code == 404
