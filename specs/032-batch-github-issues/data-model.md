# Data Model — Batch GitHub Issues (032)

No new tables. No schema changes.

- **ApprovalRequest.action_context (013, existing)**: carries the pending batch
  (`kind`, `task_ids`, `repository_link_id`) — 016's stash pattern.
- **task_github_refs (007/016, existing)**: one row per created issue, written by the
  batch executor exactly as 016's finalize writes it.
- **Branch suggestion**: derived, never stored.
