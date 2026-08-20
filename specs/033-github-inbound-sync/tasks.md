# Tasks: GitHub Inbound Sync

**Input**: plan.md, spec.md (US1 mirror P1, US2 divergence P2, US3 auto-move P3)

## Phase 1: Setup
- [X] T001 Confirm dev stack up, migration numbering vs main head (0021)

## Phase 2: Foundational
- [X] T002 Migration 0025_github_inbound_sync.py: webhook_deliveries, github_ref_items, task_github_refs +issue_state/+issue_state_updated_at/+diverged, project_sync_settings, github_connections +encrypted_webhook_secret in apps/api/migrations/versions/0025_github_inbound_sync.py
- [X] T003 Models + repositories for the new tables in apps/api/src/agenith/integrations/github/infrastructure/models.py & repository.py
- [X] T004 domain/webhook.py: verify_signature (HMAC-SHA256 constant-time), parse_event, extract_issue_refs in apps/api/src/agenith/integrations/github/domain/webhook.py
- [X] T005 [P] Unit tests for webhook domain (signature ok/bad, #N extraction, unsupported events) in apps/api/tests/integrations/github/test_webhook_domain.py
- [ ] T006 Webhook secret set/rotate alongside 016 connection (owner-only) in apps/api/src/agenith/integrations/github/application/connect.py & api/router.py

## Phase 3: US1 — Mirror (P1)
- [ ] T007 [US1] process_webhook.py: dedup by delivery id, route issues/pull_request/push/check_suite, mirror updates, out-of-order drop, 202 no-effect paths in apps/api/src/agenith/integrations/github/application/process_webhook.py
- [ ] T008 [US1] Public route POST /webhooks/github/{organization_id} (401 uniform, 202 always else) in apps/api/src/agenith/integrations/github/api/webhook_router.py
- [ ] T009 [US1] Mirror read GET /tasks/{task_id}/integrations/github/mirror + activity entries in apps/api/src/agenith/integrations/github/api/router.py
- [ ] T010 [P] [US1] Tests: signed issue close mirrors state w/o domain change, PR/commit/check items, dedup replay, invalid signature, unlinked 202 in apps/api/tests/integrations/github/test_webhook_mirror.py
- [ ] T011 [US1] Web: mirror panel on TaskDetail (issue state, PRs, commits, checks) + i18n in apps/web/src/features/tasks/TaskDetail.tsx
- [ ] T012 [P] [US1] Web tests in apps/web/tests/tasks/TaskMirror.test.tsx

## Phase 4: US2 — Divergence (P2)
- [ ] T013 [US2] Divergence computation on mirror write + clear on task move in apps/api/src/agenith/integrations/github/application/process_webhook.py & tasks move service hook
- [ ] T014 [P] [US2] Tests: diverged set/cleared, open never diverges in apps/api/tests/integrations/github/test_webhook_divergence.py
- [ ] T015 [US2] Web: diverged badge on TaskDetail/board + i18n in apps/web/src/features/tasks/TaskDetail.tsx

## Phase 5: US3 — Auto-move (P3)
- [ ] T016 [US3] project_sync_settings routes (GET/PUT, admin capability) + auto-move via 013 INTERNAL_WRITE (AUTO move+record; HUMAN_REQUIRED approval request; approved re-drive) in apps/api/src/agenith/integrations/github/application/sync_settings.py & process_webhook.py
- [ ] T017 [P] [US3] Tests: default OFF no move, AUTO moves+records, HUMAN_REQUIRED zero moves until approve, removed column = OFF in apps/api/tests/integrations/github/test_webhook_automove.py
- [ ] T018 [US3] Web: settings toggle + target column picker + i18n in apps/web/src/features/settings/

## Phase 6: Polish
- [ ] T019 [P] check_033_inbound_sync.py registered in scripts/validate/run.py
- [ ] T020 [P] Docs: GITHUB-INTEGRATION.md inbound section; confirm ADR-0014 committed
- [ ] T021 Full gates + quickstart; re-point migration down_revision if 029-031 merged
