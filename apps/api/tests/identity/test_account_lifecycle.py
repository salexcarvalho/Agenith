"""Contract tests for feature 025 — User Account Lifecycle.

Needs real Organizations, so tests/identity/conftest.py's `_clean_tables` was extended to
also clean tenancy tables (matching tests/tenancy_conftest_shared.py's list); only the plain
helper functions are imported here, following the same pattern as
tests/memberships/test_approve_reject_invitation.py and siblings.
"""
from __future__ import annotations

import uuid

import pytest

from tests.tasks.conftest import setup_project_with_board
from tests.tenancy_conftest_shared import (
    new_client_for,
    register_and_login,
    seed_organization_membership,
    seed_project_membership,
    user_id_of,
)


def _csrf(c) -> dict[str, str]:
    return {"X-CSRF-Token": c.cookies["agenith_csrf"]}


def _get_user(user_id):
    from agenith.identity.api import dependencies as deps_module
    from agenith.identity.infrastructure.models import UserModel

    db = deps_module._session_factory()
    try:
        return db.get(UserModel, uuid.UUID(str(user_id)))
    finally:
        db.close()


def _audit_events_for(user_id):
    from sqlalchemy import select

    from agenith.identity.api import dependencies as deps_module
    from agenith.identity.infrastructure.models import AuthAuditEventModel

    db = deps_module._session_factory()
    try:
        stmt = select(AuthAuditEventModel).where(
            AuthAuditEventModel.user_id == uuid.UUID(str(user_id))
        )
        return list(db.execute(stmt).scalars())
    finally:
        db.close()


def test_deactivate_self_service(client, sent_emails):
    register_and_login(client, sent_emails, "member@example.com")
    user_id = user_id_of(client)

    response = client.post("/auth/account/deactivate", headers=_csrf(client))
    assert response.status_code == 204
    assert "agenith_session" not in client.cookies

    user = _get_user(user_id)
    assert user.lifecycle_state.value == "inactive"
    assert user.deactivated_by_user_id == user.id


def test_deactivate_blocked_login(client, sent_emails):
    register_and_login(client, sent_emails, "member2@example.com")
    user_id = user_id_of(client)
    csrf_headers = _csrf(client)

    deactivate_response = client.post("/auth/account/deactivate", headers=csrf_headers)
    assert deactivate_response.status_code == 204

    user = _get_user(user_id)
    assert user.lifecycle_state.value == "inactive"
    assert user.deactivated_by_user_id == user.id

    login_response = client.post(
        "/auth/login", json={"email": "member2@example.com", "password": "Str0ng!Pass"}
    )
    assert login_response.status_code == 401
    assert login_response.json()["detail"]["error"]["code"] == "account_deactivated"

    events = {e.event_type for e in _audit_events_for(user_id)}
    assert "account_deactivated" in events


def test_deactivate_last_owner_blocked(client, sent_emails):
    register_and_login(client, sent_emails, "owner@example.com")
    org = client.post("/organizations", json={"name": "SoloOrg"}).json()

    response = client.post("/auth/account/deactivate", headers=_csrf(client))
    assert response.status_code == 409
    body = response.json()
    assert body["detail"]["error"]["code"] == "last_active_owner"
    assert org["id"] in body["detail"]["error"]["organization_ids"]

    # Deactivation must not have partially applied.
    user_id = user_id_of(client)
    user = _get_user(user_id)
    assert user.lifecycle_state.value == "active"


def test_deactivate_administrative(client, sent_emails):
    register_and_login(client, sent_emails, "admin@example.com")
    org = client.post("/organizations", json={"name": "AdminOrg"}).json()
    admin_user_id = user_id_of(client)

    member_client = new_client_for(client, sent_emails, "plainmember@example.com")
    member_user_id = user_id_of(member_client)
    seed_organization_membership(member_user_id, org["id"], "MEMBER")

    # A MEMBER (no ASSIGN_ORG_ROLE) cannot administratively deactivate anyone.
    forbidden = member_client.post(
        f"/organizations/{org['id']}/members/{admin_user_id}/deactivate"
    )
    assert forbidden.status_code == 403

    # The OWNER can deactivate the plain member.
    ok = client.post(f"/organizations/{org['id']}/members/{member_user_id}/deactivate")
    assert ok.status_code == 204
    assert _get_user(member_user_id).lifecycle_state.value == "inactive"

    # Deactivating a non-member of this organization returns 404, not 403 (IDOR convention).
    outsider_client = new_client_for(client, sent_emails, "outsider@example.com")
    outsider_id = user_id_of(outsider_client)
    not_found = client.post(f"/organizations/{org['id']}/members/{outsider_id}/deactivate")
    assert not_found.status_code == 404


def test_reactivate_self_deactivated(client, sent_emails):
    register_and_login(client, sent_emails, "selfreactivate@example.com")
    user_id = user_id_of(client)

    client.post("/auth/account/deactivate", headers=_csrf(client))
    assert _get_user(user_id).lifecycle_state.value == "inactive"

    reactivate = client.post(
        "/auth/account/reactivate", json={"email": "selfreactivate@example.com"}
    )
    assert reactivate.status_code == 204
    assert _get_user(user_id).lifecycle_state.value == "active"
    assert _get_user(user_id).deactivated_by_user_id is None

    login = client.post(
        "/auth/login",
        json={"email": "selfreactivate@example.com", "password": "Str0ng!Pass"},
    )
    assert login.status_code == 200


def test_reactivate_administrative_blocks_self(client, sent_emails):
    register_and_login(client, sent_emails, "adminreact@example.com")
    org = client.post("/organizations", json={"name": "ReactOrg"}).json()

    member_client = new_client_for(client, sent_emails, "reactmember@example.com")
    member_user_id = user_id_of(member_client)
    seed_organization_membership(member_user_id, org["id"], "MEMBER")

    client.post(f"/organizations/{org['id']}/members/{member_user_id}/deactivate")
    assert _get_user(member_user_id).lifecycle_state.value == "inactive"

    # Anti-enumeration: still 204, but no actual state change for an administratively
    # deactivated account.
    self_attempt = client.post(
        "/auth/account/reactivate", json={"email": "reactmember@example.com"}
    )
    assert self_attempt.status_code == 204
    assert _get_user(member_user_id).lifecycle_state.value == "inactive"


def test_reactivate_administrative_by_admin(client, sent_emails):
    register_and_login(client, sent_emails, "adminreact2@example.com")
    org = client.post("/organizations", json={"name": "ReactOrg2"}).json()

    member_client = new_client_for(client, sent_emails, "reactmember2@example.com")
    member_user_id = user_id_of(member_client)
    seed_organization_membership(member_user_id, org["id"], "MEMBER")

    client.post(f"/organizations/{org['id']}/members/{member_user_id}/deactivate")

    admin_reactivate = client.post(
        f"/organizations/{org['id']}/members/{member_user_id}/reactivate"
    )
    assert admin_reactivate.status_code == 204
    assert _get_user(member_user_id).lifecycle_state.value == "active"


def test_reactivate_deleted_account_rejected(client, sent_emails):
    register_and_login(client, sent_emails, "deletedreact@example.com")
    user_id = user_id_of(client)

    delete_response = client.post(
        "/auth/account/delete", json={"confirmation": "DELETE"}, headers=_csrf(client)
    )
    assert delete_response.status_code == 204

    reactivate = client.post(
        "/auth/account/reactivate", json={"email": "deletedreact@example.com"}
    )
    # Anti-enumeration: still 204, but the account remains deleted (email was anonymized so
    # this lookup by original email would not even match a live account).
    assert reactivate.status_code == 204
    assert _get_user(user_id).lifecycle_state.value == "deleted"


def test_delete_self_service(client, sent_emails):
    register_and_login(client, sent_emails, "deleteme@example.com")
    user_id = user_id_of(client)

    response = client.post(
        "/auth/account/delete", json={"confirmation": "DELETE"}, headers=_csrf(client)
    )
    assert response.status_code == 204

    user = _get_user(user_id)
    assert user.lifecycle_state.value == "deleted"
    assert user.email != "deleteme@example.com"
    assert user.email.startswith("deleted-")

    login = client.post(
        "/auth/login", json={"email": "deleteme@example.com", "password": "Str0ng!Pass"}
    )
    assert login.status_code == 401


def test_delete_confirmation_mismatch(client, sent_emails):
    register_and_login(client, sent_emails, "wrongconfirm@example.com")
    user_id = user_id_of(client)

    response = client.post(
        "/auth/account/delete", json={"confirmation": "delete"}, headers=_csrf(client)
    )
    assert response.status_code == 422
    assert response.json()["detail"]["error"]["code"] == "confirmation_mismatch"
    assert _get_user(user_id).lifecycle_state.value == "active"


def test_delete_last_owner_blocked(client, sent_emails):
    register_and_login(client, sent_emails, "soledeleter@example.com")
    org = client.post("/organizations", json={"name": "SoleDeleteOrg"}).json()

    response = client.post(
        "/auth/account/delete", json={"confirmation": "DELETE"}, headers=_csrf(client)
    )
    assert response.status_code == 409
    body = response.json()
    assert body["detail"]["error"]["code"] == "last_active_owner"
    assert org["id"] in body["detail"]["error"]["organization_ids"]


def test_delete_preserves_referential_integrity(client, sent_emails):
    _org, _ws, project, board = setup_project_with_board(client, sent_emails, "delint")
    column_id = board["columns"][0]["id"]
    task = client.post(
        f"/boards/{board['id']}/tasks", json={"column_id": column_id, "title": "T"}
    ).json()

    member_client = new_client_for(client, sent_emails, "delint-member@example.com")
    member_user_id = user_id_of(member_client)
    seed_project_membership(member_user_id, project["id"], "MEMBER")

    member_client.post(
        f"/tasks/{task['id']}/comments", json={"body": "note from soon-deleted user"}
    )

    delete_response = member_client.post(
        "/auth/account/delete",
        json={"confirmation": "DELETE"},
        headers=_csrf(member_client),
    )
    assert delete_response.status_code == 204

    members_after = client.get(f"/projects/{project['id']}/members").json()["members"]
    deleted_member = next(m for m in members_after if m["user_id"] == str(member_user_id))
    assert deleted_member["email"] != "delint-member@example.com"
    assert deleted_member["email"].startswith("deleted-")

    activity = client.get(f"/tasks/{task['id']}/activity").json()["events"]
    comment_events = [e for e in activity if e["type"] == "comment"]
    assert len(comment_events) == 1
    assert comment_events[0]["actor_user_id"] == str(member_user_id)
    assert comment_events[0]["data"]["body"] == "note from soon-deleted user"

    task_after = client.get(f"/tasks/{task['id']}").json()
    assert task_after["id"] == task["id"]


def test_delete_audit_before_anonymization(client, sent_emails):
    register_and_login(client, sent_emails, "auditdelete@example.com")
    user_id = user_id_of(client)

    client.post(
        "/auth/account/delete", json={"confirmation": "DELETE"}, headers=_csrf(client)
    )

    events = _audit_events_for(user_id)
    event_types = [e.event_type for e in events]
    assert "account_deletion_requested" in event_types
    assert "account_deleted" in event_types
    requested_idx = event_types.index("account_deletion_requested")
    deleted_idx = event_types.index("account_deleted")
    assert requested_idx < deleted_idx


@pytest.mark.parametrize(
    "path",
    [
        "/auth/account/delete/administrative",
    ],
)
def test_delete_no_administrative_endpoint(client, sent_emails, path):
    register_and_login(client, sent_emails, "noadmindelete@example.com")
    response = client.post(path, json={"confirmation": "DELETE"}, headers=_csrf(client))
    assert response.status_code == 404
