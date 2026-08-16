"""Contract tests for feature 025 — Organization ownership transfer."""
from __future__ import annotations

import threading
import uuid

from tests.tenancy_conftest_shared import (
    new_client_for,
    register_and_login,
    seed_organization_membership,
    user_id_of,
)


def _get_user(user_id):
    from agenith.identity.api import dependencies as deps_module
    from agenith.identity.infrastructure.models import UserModel

    db = deps_module._session_factory()
    try:
        return db.get(UserModel, uuid.UUID(str(user_id)))
    finally:
        db.close()


def _org_membership(user_id, organization_id):
    from agenith.identity.api import dependencies as deps_module
    from agenith.memberships.infrastructure.repository import MembershipRepository

    db = deps_module._session_factory()
    try:
        return MembershipRepository(db).get_organization_membership(
            uuid.UUID(str(user_id)), uuid.UUID(str(organization_id))
        )
    finally:
        db.close()


def _authz_audit_events(organization_id):
    from sqlalchemy import select

    from agenith.identity.api import dependencies as deps_module
    from agenith.memberships.infrastructure.models import AuthorizationAuditEventModel

    db = deps_module._session_factory()
    try:
        stmt = select(AuthorizationAuditEventModel).where(
            AuthorizationAuditEventModel.organization_id == uuid.UUID(str(organization_id))
        )
        return list(db.execute(stmt).scalars())
    finally:
        db.close()


def test_transfer_ownership_success(client, sent_emails):
    register_and_login(client, sent_emails, "owner-transfer@example.com")
    org = client.post("/organizations", json={"name": "TransferOrg"}).json()
    owner_id = user_id_of(client)

    member_client = new_client_for(client, sent_emails, "target-transfer@example.com")
    target_id = user_id_of(member_client)
    seed_organization_membership(target_id, org["id"], "MEMBER")

    response = client.post(
        f"/organizations/{org['id']}/ownership-transfer", json={"to_user_id": str(target_id)}
    )
    assert response.status_code == 204

    assert _org_membership(target_id, org["id"]).role.value == "OWNER"
    assert _org_membership(owner_id, org["id"]).role.value == "ADMIN"

    events = [e for e in _authz_audit_events(org["id"]) if e.event_type == "ownership_transferred"]
    assert len(events) == 1
    assert events[0].event_metadata["from_user_id"] == str(owner_id)
    assert events[0].event_metadata["to_user_id"] == str(target_id)


def test_transfer_ownership_non_member_rejected(client, sent_emails):
    register_and_login(client, sent_emails, "owner-nonmember@example.com")
    org = client.post("/organizations", json={"name": "NonMemberOrg"}).json()
    owner_id = user_id_of(client)

    outsider_client = new_client_for(client, sent_emails, "outsider-transfer@example.com")
    outsider_id = user_id_of(outsider_client)

    response = client.post(
        f"/organizations/{org['id']}/ownership-transfer", json={"to_user_id": str(outsider_id)}
    )
    assert response.status_code == 404
    assert _org_membership(owner_id, org["id"]).role.value == "OWNER"


def test_transfer_ownership_non_owner_forbidden(client, sent_emails):
    register_and_login(client, sent_emails, "owner-forbidden@example.com")
    org = client.post("/organizations", json={"name": "ForbiddenOrg"}).json()

    admin_client = new_client_for(client, sent_emails, "admin-forbidden@example.com")
    admin_id = user_id_of(admin_client)
    seed_organization_membership(admin_id, org["id"], "ADMIN")

    target_client = new_client_for(client, sent_emails, "target-forbidden@example.com")
    target_id = user_id_of(target_client)
    seed_organization_membership(target_id, org["id"], "MEMBER")

    response = admin_client.post(
        f"/organizations/{org['id']}/ownership-transfer", json={"to_user_id": str(target_id)}
    )
    assert response.status_code == 403


def test_transfer_ownership_self_rejected(client, sent_emails):
    register_and_login(client, sent_emails, "owner-self@example.com")
    org = client.post("/organizations", json={"name": "SelfOrg"}).json()
    owner_id = user_id_of(client)

    response = client.post(
        f"/organizations/{org['id']}/ownership-transfer", json={"to_user_id": str(owner_id)}
    )
    assert response.status_code == 422
    assert response.json()["detail"]["error"]["code"] == "self_transfer"


def test_transfer_and_deactivate_race(client, sent_emails):
    """Concurrency guard (research.md Decision 2 / spec Edge Cases): a sole OWNER's
    deactivation attempt and their own ownership transfer, fired concurrently, must never
    both succeed in a way that leaves the Organization without an active OWNER."""
    register_and_login(client, sent_emails, "race-owner@example.com")
    org = client.post("/organizations", json={"name": "RaceOrg"}).json()

    member_client = new_client_for(client, sent_emails, "race-target@example.com")
    target_id = user_id_of(member_client)
    seed_organization_membership(target_id, org["id"], "MEMBER")

    results: dict[str, int] = {}

    def _do_transfer():
        resp = client.post(
            f"/organizations/{org['id']}/ownership-transfer",
            json={"to_user_id": str(target_id)},
        )
        results["transfer"] = resp.status_code

    def _do_deactivate():
        resp = client.post("/auth/account/deactivate")
        results["deactivate"] = resp.status_code

    t1 = threading.Thread(target=_do_transfer)
    t2 = threading.Thread(target=_do_deactivate)
    t1.start()
    t2.start()
    t1.join()
    t2.join()

    # Regardless of interleaving, the Organization must end with at least one active OWNER.
    from agenith.identity.api import dependencies as deps_module
    from agenith.memberships.infrastructure.repository import MembershipRepository

    db = deps_module._session_factory()
    try:
        active_owner_count = MembershipRepository(db).count_active_owners_for_update(
            uuid.UUID(org["id"])
        )
        db.commit()
    finally:
        db.close()
    assert active_owner_count >= 1
