"""Resolve a registered account by email for invitation proposal (feature 027).

Authorization (the caller must already hold Capability.PROPOSE_INVITATION on the target
Project) is enforced by the router, identical to the existing ID-based propose-invitation
route — this service performs only the pure lookup.
"""
from __future__ import annotations

from sqlalchemy.orm import Session as DbSession

from agenith.identity.infrastructure.models import UserModel
from agenith.identity.infrastructure.repository import UserRepository


def lookup_invitee_by_email(db: DbSession, email: str) -> UserModel | None:
    return UserRepository(db).get_by_email(email)
