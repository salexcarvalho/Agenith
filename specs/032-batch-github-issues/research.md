# Research — Batch GitHub Issues (032)

## Decision 1: The batch is transient; 013's action_context is the pending store

**Decision**: No `issue_batches` table. The blocked batch stashes `{kind:
"github_issue_batch", task_ids, repository_link_id}` in the ApprovalRequest's
action_context (016's exact stash pattern); execution reads it back. Durable state is
what already exists: one `task_github_refs` row per created issue.

**Rationale**: A batch has no lifecycle beyond pending→executed; persisting it would
duplicate 013's request. 016 set the precedent for exactly this shape.

## Decision 2: Execution loops 016's GitHub boundary per task, no rollback

Each task's issue uses the same client call and ref-write as 016's finalize; failures
are caught per task and reported. External writes are not transactional (spec FR-004);
partial success is honest success.

## Decision 3: Branch suggestion is a pure domain function

`feature/<task.id hex[:8]>-<slug>` with slug = NFKD → ASCII → lowercase → non-alnum→`-`
→ trim → ≤40 chars; empty slug falls back to the ref alone. Lives in
tasks/domain/branch_name.py; exposed on the task detail response and appended to issue
bodies by both the single (016) and batch (032) paths.

## Decision 4: Batch cap of 30

GitHub's secondary rate limits punish content-creation bursts; 30 sequential creations
stay comfortably under them and bound the approver's review surface. Named constant.
