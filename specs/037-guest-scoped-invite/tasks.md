# Tasks: Guest Scoped Invite

## Phase 1: Foundational
- [X] T001 Migration 0028_guest_role.py (ALTER TYPE project_role ADD VALUE 'GUEST') in apps/api/migrations/versions/
- [X] T002 ProjectRole.GUEST + matrix entry (4 capabilities, ADR-0015) in apps/api/src/agenith/memberships/domain/

## Phase 2: US1+US2
- [X] T003 [P] [US1] Matrix unit tests: granted 4, denied sample of all others in apps/api/tests/memberships/test_guest_role.py
- [X] T004 [US1] Integration: invite GUEST end-to-end → brainstorm view/card create/idea comment OK in the same file
- [X] T005 [US2] Integration: denial battery (idea create/transition, board/task create, files, agents, approvals, memory, github, governance) in the same file
- [X] T006 [US1] Web: GUEST in role selectors in apps/web/src/features/members/
- [X] T007 [P] [US1] Web test asserting the option exists in apps/web/tests/members/

## Phase 3: Polish
- [X] T008 [P] check_037_guest.py registered in scripts/validate/run.py
- [X] T009 Full gates + quickstart; ADR-0015 committed
