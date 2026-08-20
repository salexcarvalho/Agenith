# GitHub Integration

## Initial source of truth

Agenith Task is authoritative. GitHub Issue is an external representation/target.

## First capabilities

- OAuth/app/token connection strategy (to be specified);
- choose accessible repositories;
- link Project to one or more repositories;
- draft issue content from a human-selected Task/Idea/spec context;
- AI may improve issue wording;
- human confirms creation under approval policy;
- create issue;
- store external ID/number/URL/repository;
- show sync/last-action state;
- retry idempotently after recoverable failures.

## Batch issue creation (feature 032)

- `POST /projects/{project_id}/github/issue-batches` submits up to 30 Tasks as one human action;
- validation runs before any GitHub call: empty selection (422), cap exceeded, task already
  linked, no repository linked — the whole batch is rejected up front;
- exactly one approval-engine (013) `EXTERNAL_WRITE` policy check covers the batch; while
  blocked, zero GitHub calls happen (202 + `approval_request_id`), and an approved request
  authorizes a re-submission of the same task set;
- execution is per-task without rollback: each outcome is `created` (with issue URL) or
  `failed` (retryable in a later batch); created links are the same durable `task_github_refs`
  records used by single-issue creation.

## Branch naming convention (feature 032)

- every issue body carries a traceability footer: `Agenith task: <id>` plus
  `Suggested branch: feature/<ref8>-<slug>` where `ref8` is the first 8 hex chars of the task id
  and `slug` is the ASCII-slugified title capped at 40 chars;
- the same suggestion is exposed as `branch_suggestion` on task responses and shown (with copy)
  on the web task detail;
- the suggestion is deterministic — same task always yields the same branch name.

## Not in initial synchronization

- arbitrary inbound overwrites of Agenith Task;
- automatic task creation from GitHub issues;
- PR merge automation;
- autonomous code changes.

## Future adapters

Use `EngineeringTrackerPort` so Azure DevOps/Jira/GitLab can be introduced without altering task domain semantics.
