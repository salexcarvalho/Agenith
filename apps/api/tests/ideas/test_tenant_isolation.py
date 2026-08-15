"""Non-enumeration / tenant-isolation tests (feature 006, T016, T035)."""
from tests.ideas.conftest import setup_project
from tests.tenancy_conftest_shared import new_client_for


class TestTenantIsolation:
    def test_non_member_cannot_create_idea(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "e")
        outsider = new_client_for(client, sent_emails, "outsider-e@example.com")

        resp = outsider.post(f"/projects/{project['id']}/ideas", json={"title": "Sneaky idea"})
        assert resp.status_code == 404, resp.text

    def test_non_member_cannot_read_idea(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "f")
        idea = client.post(f"/projects/{project['id']}/ideas", json={"title": "Secret"}).json()
        outsider = new_client_for(client, sent_emails, "outsider-f@example.com")

        resp = outsider.get(f"/ideas/{idea['id']}")
        assert resp.status_code == 404, resp.text

    def test_non_member_cannot_read_comments_or_history(self, client, sent_emails):
        _org, _ws, project = setup_project(client, sent_emails, "g")
        idea = client.post(f"/projects/{project['id']}/ideas", json={"title": "Secret2"}).json()
        outsider = new_client_for(client, sent_emails, "outsider-g@example.com")

        assert outsider.post(f"/ideas/{idea['id']}/comments", json={"body": "hi"}).status_code == 404
        assert outsider.get(f"/ideas/{idea['id']}/activity").status_code == 404
