# Quickstart: User Account Lifecycle

Validates the feature end-to-end against a disposable Postgres instance, following the same
harness convention as prior features (`AGENITH_TEST_DATABASE_URL`, `apps/api/.venv`).

## Prerequisites

- `agenith-test-pg` container running (`test:test@localhost:55432/test`).
- Migrations applied up to the new `00XX_user_lifecycle_state` revision.
- `apps/api/.venv` activated.

## Scenario 1 — Self-deactivation and reactivation

1. Register and verify a user account that is not an Organization OWNER.
2. `POST /auth/account/deactivate` with the authenticated session → expect `204`, and the
   session cookie is cleared.
3. Attempt to log in again → expect a distinct `account_deactivated` error, not
   `invalid_credentials`.
4. `POST /auth/account/reactivate` with the account's email → expect `204`.
5. Log in again → expect success.

**Expected outcome**: account cycles active → inactive → active; one `account_deactivated`
and one `account_reactivated` audit entry exist for the user.

## Scenario 2 — Last-active-OWNER protection

1. Create an Organization with a single OWNER (`user A`).
2. `POST /auth/account/deactivate` as `user A` → expect `409` with
   `{"error": {"code": "last_active_owner", "organization_ids": ["<org id>"]}}`.
3. Add `user B` as an existing member, then `POST /organizations/{id}/ownership-transfer`
   with `{"to_user_id": "<B>"}` as `user A` → expect `204`; `user A` is now `ADMIN`, `user B`
   is `OWNER`.
4. Retry `POST /auth/account/deactivate` as `user A` → expect `204` (no longer the sole
   OWNER).

**Expected outcome**: deactivation is blocked, then succeeds only after transfer; one
`OWNERSHIP_TRANSFERRED` audit entry exists.

## Scenario 3 — Concurrency guard

1. Create an Organization with a single OWNER (`user A`), no other members.
2. Fire two concurrent `POST /auth/account/deactivate` requests as `user A` in the same
   test (or two concurrent ownership-transfer attempts racing a deactivation).

**Expected outcome**: at most one request can ever succeed in a way that would remove the
last OWNER; every code path that would leave zero active OWNERs is rejected — verified by
asserting the Organization always has ≥ 1 active OWNER membership row after both requests
resolve, regardless of interleaving.

## Scenario 4 — Deletion and anonymization

1. Register a user, create a Task authored by them in some Project they're a member of
   (non-OWNER of any Organization).
2. `POST /auth/account/delete` with `{"confirmation": "DELETE"}` → expect `204`.
3. `GET` the Task as another member → author display name is the anonymized
   `UserProfile` value (no original email/name retrievable anywhere), Task id/content
   unchanged.
4. Attempt login with the original credentials → rejected permanently.
5. Attempt `POST /auth/account/reactivate` with the original email → no state change (still
   `204` per anti-enumeration, but account remains `deleted` — verify via direct DB check
   in the test, not via the API).

**Expected outcome**: personal identifiers gone, historical content intact and attributed to
an anonymized label, deletion is irreversible.

## Scenario 5 — Administrative deactivation vs. self-reactivation boundary

1. Organization ADMIN deactivates `user C` (a non-OWNER member) via
   `POST /organizations/{id}/members/{C}/deactivate`.
2. `user C` attempts `POST /auth/account/reactivate` with their own email → account remains
   `inactive` (verify via DB — response is still `204` per anti-enumeration).
3. The same Organization ADMIN calls
   `POST /organizations/{id}/members/{C}/reactivate` → expect `204`, account becomes
   `active`.

**Expected outcome**: self-reactivation is a no-op for administratively-deactivated
accounts; only an Organization ADMIN/OWNER can reverse it (FR-007).

## Validation commands

```bash
cd apps/api
AGENITH_TEST_DATABASE_URL="postgresql+psycopg://test:test@localhost:55432/test" \
  .venv/bin/python -m pytest tests/identity/test_account_lifecycle.py \
  tests/memberships/test_ownership_transfer.py -v
.venv/bin/ruff check src tests
.venv/bin/mypy src
```

```bash
cd apps/web
npx vitest run src/features/settings/AccountLifecycle.test.tsx \
  src/features/members/OwnershipTransferDialog.test.tsx
npm run build
```
