# Implementation Plan: GitHub Inbound Sync

**Branch**: `033-github-inbound-sync` | **Date**: 2026-08-20 | **Spec**: [spec.md](spec.md)

## Summary
Inbound webhooks as pure mirror per ADR-0014: signed deliveries (HMAC-SHA256, org-scoped
secret) are deduped by delivery id, routed by event type, and update only mirrored external
state (issue state, PR/commit/check items) on the existing task_github_refs link — never a
Task domain field. Divergence (issue closed + task not in final column) is computed and
displayed, resolved only by existing human moves. Optional per-project auto-move on issue
close goes through 013 as INTERNAL_WRITE (AUTO moves + records; HUMAN_REQUIRED creates an
approval request; poll-on-read re-drive on the next matching event or approval read).

## Technical Context
Python 3.13 / React 19 · extends 016's github module · 1 additive migration (webhook
deliveries, ref items, mirror fields, sync settings) · pytest/vitest/check_033 · public
webhook route (signature-authed, non-enumerating 202s) + settings/read routes.
Migration numbered 0025 with down_revision 0021 (main's head); re-point to 0024 when the
029-031 stack merges (noted in tasks T017).

## Constitution Check
II/III PASS — inbound events never write domain; the only domain write (auto-move) is
opt-in, default OFF, and policy-gated via 013. VII PASS — no outbound calls; payload-only
parsing. X PASS — additive migration. XII PASS — every applied event is an auditable
activity entry with delivery id. XIII PASS — mirror/divergence UI keys in pt-BR + en-US.
XVIII PASS — extends ADR-0007 via ADR-0014 (committed with this feature). No violations.

## Key Decisions (research)
1. **Webhook endpoint**: `POST /webhooks/github/{organization_id}` — unauthenticated
   session-wise; auth IS the HMAC signature against the org's stored webhook secret
   (set alongside 016's connection). Invalid signature → 401 uniform; valid-but-unmatched
   → 202 empty (no enumeration).
2. **Dedup**: `webhook_deliveries` table, unique(delivery_id); replay hits the unique and
   returns 202 with zero side effects (SC-002).
3. **Mirror storage**: additive columns on task_github_refs (`issue_state`,
   `issue_state_updated_at`, `diverged`) + new `github_ref_items` (kind: pr|commit|check,
   identifier, url, state) FK'd to the ref. Out-of-order guard: events older than
   `issue_state_updated_at` (GitHub's `updated_at`) are dropped.
4. **Correlation**: PR/push events match issues via `#N` / issue-URL references in payload
   title/body/commit messages against the repo's linked refs (external_id). No outbound
   enrichment calls.
5. **Divergence**: derived at write time — mirrored `closed` while task's column is not the
   board's last column (by position) ⇒ `diverged=true`; recomputed on task move (clears).
6. **Auto-move**: `project_sync_settings` (project_id unique, auto_move_on_issue_close,
   target_column_id). ON + AUTO ⇒ move via 007's move machinery recorded as system sync
   activity; ON + HUMAN_REQUIRED ⇒ approval request with action_context {kind:
   "github_auto_move", task_id, target_column_id}; approved request is honored when the
   task detail/mirror is next read (013's poll-on-read pattern).

## Project Structure
```
apps/api/migrations/versions/0025_github_inbound_sync.py
apps/api/src/agenith/integrations/github/domain/webhook.py        # signature, parsing, #N extraction
apps/api/src/agenith/integrations/github/application/process_webhook.py
apps/api/src/agenith/integrations/github/application/sync_settings.py
apps/api/src/agenith/integrations/github/api/webhook_router.py    # public POST
apps/api/src/agenith/integrations/github/api/router.py            # +settings + mirror read
apps/api/src/agenith/integrations/github/infrastructure/models.py # +3 models, ref columns
apps/api/tests/integrations/github/test_webhook_*.py
apps/web/src/features/tasks/TaskDetail.tsx                        # mirror panel + diverged badge
apps/web/src/features/settings/…                                  # sync toggle (project settings)
scripts/validate/check_033_inbound_sync.py
docs/adr/0014-github-inbound-sync-conflict-rules.md
```

## Complexity Tracking
Webhook route is the first signature-authed public write endpoint — reviewed under security
gate (uniform 401, constant-time compare, no resource enumeration, secret encrypted at rest
with the same Fernet key wrapping as 016 credentials).
