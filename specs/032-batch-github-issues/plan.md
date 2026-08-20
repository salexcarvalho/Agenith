# Implementation Plan: Batch GitHub Issues

**Branch**: `032-batch-github-issues` | **Date**: 2026-08-20 | **Spec**: [spec.md](spec.md)

## Summary
Batch issue creation as one human decision: up-front validation, one 013 EXTERNAL_WRITE
check (blocked batches stash task ids in the request's action_context — 016's pattern),
then per-task execution at 016's GitHub boundary with per-task outcomes and no rollback.
Plus a derived canonical branch suggestion per task, surfaced on the task and embedded
in issue bodies as 033's future matching hook. No new tables.

## Technical Context
Python 3.13 / React 19 · reuses 013/016 · no schema change · pytest/vitest/check_032 ·
2 routes touched (1 new, 1 extended) · batch cap 30.

## Constitution Check
II/III (one human action, policy-gated) PASS · VII (GithubClient port only) PASS ·
XII (per-task refs + request context) PASS · XVIII (ADR 0007 source of truth) PASS ·
XIII/XVI PASS. No violations.

## Project Structure
```
apps/api/src/agenith/tasks/domain/branch_name.py          # pure suggestion function
apps/api/src/agenith/integrations/github/application/create_issue_batch.py
apps/api/src/agenith/integrations/github/api/router.py    # +POST issue-batches
apps/api/src/agenith/tasks/api/router.py                  # task detail +branch_suggestion
apps/api/tests/integrations/github/test_issue_batch.py
apps/api/tests/tasks/test_branch_suggestion.py
apps/web/src/features/boards/BoardDetail.tsx              # batch action + selection
apps/web/src/features/tasks/TaskDetail.tsx                # branch suggestion + copy
scripts/validate/check_032_issue_batches.py
```

## Complexity Tracking
*(empty)*
