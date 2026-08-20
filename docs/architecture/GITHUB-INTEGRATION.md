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

## Inbound sync (feature 033, ADR-0014)

- `POST /webhooks/github/{organization_id}`: public, signature-authed (HMAC-SHA256 against the
  org's webhook secret, stored Fernet-encrypted next to the connection credential); invalid or
  unverifiable deliveries get a uniform 401; everything else 202 — no resource enumeration;
- deliveries are deduplicated by `X-GitHub-Delivery` (replay = zero effects) and recorded in
  `webhook_deliveries` for audit;
- events update only mirrored state: issue open/closed on the task's GitHub link, plus
  PR/commit/check items (`github_ref_items`) correlated via `#N` / issue-URL references —
  never a Task domain field;
- divergence: mirrored `closed` while the task is outside its board's last column marks the
  link `diverged`; a human move recomputes and clears it — the system never resolves silently;
- auto-move (`/projects/{id}/github/sync-settings`, default OFF): when enabled, issue close
  triggers an INTERNAL_WRITE policy check (013) attributed to the human who enabled it —
  AUTO moves; HUMAN_REQUIRED creates an approval request honored on the next mirror read.

## Not in initial synchronization

- arbitrary inbound overwrites of Agenith Task;
- automatic task creation from GitHub issues;
- PR merge automation;
- autonomous code changes.

## Future adapters

Use `EngineeringTrackerPort` so Azure DevOps/Jira/GitLab can be introduced without altering task domain semantics.
