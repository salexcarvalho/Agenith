# Implementation Plan: Guest Scoped Invite

**Branch**: `037-guest-scoped-invite` (from main) | **Date**: 2026-08-20 | **Spec**: [spec.md](spec.md)

## Summary
Additive GUEST project role: ALTER TYPE project_role ADD VALUE 'GUEST' (migration 0028),
one matrix entry with exactly 4 capabilities (ADR-0015), GUEST in the web role selectors.
Everything else is already fail-closed by the matrix — the work is mostly tests proving it.

## Constitution Check
II/III PASS (invite still human-approved via 027). X PASS (additive enum value; PG12+ allows
ADD VALUE in transaction). XII PASS (same audit path). XVI PASS. Security review: the denied
battery is the deliverable. No violations.

## Project Structure
```
apps/api/migrations/versions/0028_guest_role.py
apps/api/src/agenith/memberships/domain/entities.py         # +GUEST
apps/api/src/agenith/memberships/domain/capability_matrix.py# +("project", GUEST) entry
apps/api/tests/memberships/test_guest_role.py
apps/web/src/features/members/{AccessGovernance,MembersList}.tsx  # +GUEST option
scripts/validate/check_037_guest.py
```

## Complexity Tracking
*(empty)*
