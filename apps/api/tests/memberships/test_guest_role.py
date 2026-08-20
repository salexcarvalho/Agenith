"""Feature 037 — GUEST role scoped to brainstorm (ADR-0015). T003-T005."""
from agenith.memberships.domain.capability_matrix import Capability, has_capability
from agenith.memberships.domain.entities import ProjectRole
from tests.tenancy_conftest_shared import (
    seed_project_membership,
    user_id_of,
)


def _flush_rate_limits():
    from agenith.identity.api import dependencies as deps_module

    deps_module._redis_client.flushall()


def _new_client(client, sent_emails, email):
    from starlette.testclient import TestClient

    _flush_rate_limits()
    other = TestClient(client.app, base_url=str(client.base_url))
    resp = other.post("/auth/register", json={"email": email, "password": "Str0ng!Pass"})
    assert resp.status_code < 400, f"register {email}: {resp.status_code} {resp.text[:200]}"
    token = sent_emails[-1]["body"].rsplit(": ", 1)[-1].strip()
    other.post("/auth/verify-email", json={"token": token})
    sent_emails.clear()
    other.post("/auth/login", json={"email": email, "password": "Str0ng!Pass"})
    return other


def _setup_project(client, sent_emails, suffix):
    from tests.tenancy_conftest_shared import register_and_login

    _flush_rate_limits()

    register_and_login(client, sent_emails, f"guest-{suffix}@example.com")
    org = client.post("/organizations", json={"name": f"GuestCo-{suffix}"}).json()
    ws = client.post("/workspaces", json={"organization_id": org["id"], "name": "WS"}).json()
    project = client.post(
        "/projects", json={"workspace_id": ws["id"], "name": "P1", "visibility": "WORKSPACE"}
    ).json()
    return org, ws, project


class TestGuestMatrix:
    def test_granted_exactly_four_capabilities(self):
        granted = [
            Capability.BRAINSTORM_VIEW,
            Capability.BRAINSTORM_CARD_CREATE,
            Capability.BRAINSTORM_CARD_EDIT,
            Capability.IDEA_COMMENT,
        ]
        for capability in granted:
            assert has_capability("project", ProjectRole.GUEST, capability), capability

    def test_denied_everything_else(self):
        for capability in Capability:
            if capability in {
                Capability.BRAINSTORM_VIEW,
                Capability.BRAINSTORM_CARD_CREATE,
                Capability.BRAINSTORM_CARD_EDIT,
                Capability.IDEA_COMMENT,
            }:
                continue
            assert not has_capability("project", ProjectRole.GUEST, capability), capability


class TestGuestIntegration:
    def test_invited_guest_participates_in_brainstorm_only(self, client, sent_emails):
        _org, _, project = _setup_project(client, sent_emails, "in")
        guest = _new_client(client, sent_emails, "guest-user@example.com")
        seed_project_membership(user_id_of(guest), project["id"], "GUEST")

        # US1: brainstorm participation
        canvas = guest.get(f"/projects/{project['id']}/brainstorm/canvas")
        assert canvas.status_code == 200, canvas.text
        card = guest.post(
            f"/projects/{project['id']}/brainstorm/cards",
            json={
                "position_x": 10.0,
                "position_y": 20.0,
                "idea": {"mode": "new", "title": "Ideia de convidado", "description": "contribuição"},
            },
        )
        assert card.status_code == 201, card.text
        edited = guest.patch(
            f"/projects/{project['id']}/brainstorm/cards/{card.json()['id']}",
            json={"position_x": 30.0, "position_y": 40.0},
        )
        assert edited.status_code == 200, edited.text

        # idea comment allowed
        idea = client.post(
            f"/projects/{project['id']}/ideas", json={"title": "Ideia", "content": "c"}
        ).json()
        comment = guest.post(f"/ideas/{idea['id']}/comments", json={"body": "Comentário de guest"})
        assert comment.status_code == 201, comment.text

    def test_denial_battery(self, client, sent_emails):
        _org, _, project = _setup_project(client, sent_emails, "deny")
        board = client.post(f"/projects/{project['id']}/boards", json={"name": "B"}).json()
        idea = client.post(
            f"/projects/{project['id']}/ideas", json={"title": "I", "content": "c"}
        ).json()
        guest = _new_client(client, sent_emails, "guest-deny-user@example.com")
        seed_project_membership(user_id_of(guest), project["id"], "GUEST")

        denials = [
            ("idea create", guest.post(f"/projects/{project['id']}/ideas", json={"title": "x", "content": "y"})),
            ("idea transition", guest.post(f"/ideas/{idea['id']}/transition", json={"to_state": "APPROVED"})),
            ("board create", guest.post(f"/projects/{project['id']}/boards", json={"name": "GB"})),
            ("task create", guest.post(f"/boards/{board['id']}/tasks", json={"column_id": board["columns"][0]["id"], "title": "T"})),
            ("file list", guest.get(f"/projects/{project['id']}/files")),
            ("approvals policy", guest.put(f"/project/{project['id']}/approvals/policy/INTERNAL_WRITE", json={"autonomy_level": "AUTO"})),
            ("memory list", guest.get(f"/projects/{project['id']}/memory")),
            ("github issue-batch/link", guest.post(f"/projects/{project['id']}/integrations/github/repositories", json={"repository_owner": "o", "repository_name": "r"})),
            ("invitation propose", guest.post(f"/projects/{project['id']}/invitations", json={"invitee_user_id": str(user_id_of(guest)), "suggested_role": "MEMBER"})),
        ]
        for label, resp in denials:
            assert resp.status_code in (403, 404), f"{label}: {resp.status_code} {resp.text[:120]}"

    def test_role_reassignment_elevates(self, client, sent_emails):
        _org, _, project = _setup_project(client, sent_emails, "elevate")
        guest = _new_client(client, sent_emails, "guest-elev-user@example.com")
        guest_id = user_id_of(guest)
        seed_project_membership(guest_id, project["id"], "GUEST")
        assert guest.post(f"/projects/{project['id']}/ideas", json={"title": "x", "content": "y"}).status_code in (403, 404)

        reassigned = client.patch(
            f"/projects/{project['id']}/members/{guest_id}", json={"role": "MEMBER"}
        )
        assert reassigned.status_code == 200, reassigned.text
        created = guest.post(f"/projects/{project['id']}/ideas", json={"title": "Agora sim", "content": "y"})
        assert created.status_code == 201, created.text
