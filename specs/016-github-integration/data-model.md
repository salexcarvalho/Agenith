# Data Model: GitHub Integration

## GithubConnection

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| organization_id | UUID (FK → Organization) | |
| encrypted_credential | bytes | Fernet-encrypted PAT/account token (010's mechanism reused, research.md Decision 2) |
| masked_display | string | Last 4 chars, safe to return (FR-002) |
| github_account_login | string | Display metadata (which GitHub account/org is connected) |
| connected_by | UUID (FK → User) | Organization OWNER (FR-001) |
| created_at | timestamptz | |
| revoked_at | timestamptz, nullable | Null = active |

Unique constraint: `(organization_id)` WHERE `revoked_at IS NULL` — one active connection per
Organization in this feature's initial scope (multiple simultaneous GitHub connections per
Organization is not required by any acceptance scenario).

## GithubRepositoryLink

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | |
| project_id | UUID (FK → Project) | |
| connection_id | UUID (FK → GithubConnection) | |
| repository_owner | string | |
| repository_name | string | |
| linked_by | UUID (FK → User) | |
| created_at | timestamptz | |

Unique constraint: `(project_id, repository_owner, repository_name)`.

## TaskGithubRef (extends 007's existing table — additive columns)

| Field | Type | Notes |
|---|---|---|
| id | UUID (PK) | *(existing, 007)* |
| task_id | UUID (FK → Task) | *(existing, 007)* |
| created_at | timestamptz | *(existing, 007)* |
| external_id | string, nullable | **new** — GitHub issue number/id, null until created |
| external_url | string, nullable | **new** |
| status | enum(`draft`,`pending_approval`,`created`), nullable | **new** — `draft` while only a title/body suggestion exists; a failed creation attempt (FR-011) writes no row at all (research.md Decision 3), so no `failed` state is ever persisted here — a failed attempt is simply absence of a row, and FR-012 explicitly treats that as eligible for retry |
| approval_request_id | UUID, nullable | **new** — denormalized reference to 013's `ApprovalRequest` (FR-009), not a hard FK, following 011/014/015's decoupling precedent |
| repository_link_id | UUID, nullable (FK → GithubRepositoryLink) | **new** |

A row with `external_id IS NULL` represents a draft/in-progress state (research.md Decision 3 — no
row exists at all until `create_issue.py`'s first step; once GitHub's call succeeds, `external_id`/
`external_url`/`status="created"` are written together in the same transaction as the row's
creation, never in two separate writes that could leave a partial state).

## Relationships Summary

```text
Organization (003) 1───0..1 GithubConnection (active)
Project (003) 1───* GithubRepositoryLink
GithubConnection 1───* GithubRepositoryLink
Task (007) 1───0..1 TaskGithubRef
GithubRepositoryLink 1───* TaskGithubRef
ApprovalRequest (013, denormalized) ─── TaskGithubRef.approval_request_id
```
