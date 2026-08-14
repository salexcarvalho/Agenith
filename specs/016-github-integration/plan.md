# Implementation Plan: GitHub Integration

**Branch**: `016-github-integration` | **Date**: 2026-08-14 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/016-github-integration/spec.md`

## Summary

Adds a `github` submodule within the existing `integrations` backend module (matching
`ARCHITECTURE.md`'s named module list) implementing `GithubConnection` (010's encrypted-credential
pattern reused for a GitHub PAT/account credential), `GithubRepositoryLink` (Project-to-repository),
and extends 007's `TaskGithubRef` structural hook with real content (external id/url/status,
approval-request reference). Issue creation is synchronous, calling GitHub's REST API directly via
`httpx` with bounded timeout/retry (011's pattern), gated by 013's `check_policy()` at EXTERNAL_WRITE
— the first feature to exercise that specific risk class as a real caller.

## Technical Context

**Language/Version**: Python 3.13 (backend), TypeScript/React 18+ (frontend Web) — both unchanged.

**Primary Dependencies**: FastAPI, SQLAlchemy 2, Alembic, `httpx`, `cryptography` (010's dependency,
reused for this feature's own credential encryption — no new crypto library needed). No new
dependency — GitHub's REST API is callable directly via `httpx` (a plain JSON REST API, no SDK
required, consistent with Constitution VII's adapter-based, no-vendor-SDK-in-domain principle).

**Storage**: PostgreSQL — 2 new tables: `GithubConnection`, `GithubRepositoryLink`, plus additive
columns on 007's existing `TaskGithubRef` table (external_id, external_url, status,
approval_request_id). No Redis usage — connection/link/issue-reference data is durable
configuration and audit-relevant state.

**Testing**: pytest + FastAPI TestClient, following 002-015's pattern, with mocked GitHub API
responses (no live GitHub calls in the test suite, consistent with 010/011's no-live-vendor-call
precedent).

**Target Platform**: Linux server (Docker Compose, backend) + browser (Web, connection/repository/
issue-creation UI) — both unchanged.

**Project Type**: Web application feature — both backend API and frontend Web UI required (Story
1's connection UI, Story 2's draft review, Story 3's creation/status display are all inherently
interactive).

**Performance Goals**: No new performance target — GitHub API latency is external and outside this
feature's control, consistent with 011's own framing for provider latency.

**Constraints**: FR-008 requires issue creation have exactly one path, all of which flow through
`check_policy()` — no shortcut endpoint (mirrors 015's FR-007 constraint exactly, applied to a
different risk class). FR-011/FR-012 require the GitHub-call-and-link-creation sequence be
effectively atomic from Agenith's state perspective — either both succeed (issue created AND
`TaskGithubRef` populated) or neither does (no orphaned link, no un-linked issue left dangling from
Agenith's perspective, even though the issue itself would still exist on GitHub if only the
link-write failed — that residual-external-object case is handled by FR-012's duplicate-prevention
on retry, not by attempting a GitHub-side rollback, since deleting a just-created issue automatically
would itself be an undesirable autonomous action).

**Scale/Scope**: 1 new backend submodule (`integrations/github`), 1 new frontend feature area
(connection/repository/issue UI), extends 007's existing `TaskGithubRef` table additively, calls 012
(drafting) and 013 (`check_policy`) as external consumers without modifying either.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|---|---|---|
| I | Spec-Driven Development mandatory | Pass | spec→clarify→plan sequence followed |
| II | Humans own project decisions | Pass | FR-006 requires explicit member review/edit of drafted content before any submission; no autonomous issue creation |
| III | Human-in-the-loop is a domain primitive | Pass | FR-008 blocks issue creation on 013's policy resolution |
| IV | Tenant and project isolation | Pass | FR-016 non-enumeration; connections/links scoped to Organization/Project |
| V | API-first architecture | Pass | Connection/repository/issue UI consumes a versioned backend API |
| VI | Modular monolith before microservices | Pass | `integrations` matches `docs/architecture/ARCHITECTURE.md`'s named module list; `github` is a submodule within it, following the pattern of provider-specific adapters living inside a shared module boundary (mirrors 010's `ai` module housing multiple provider adapters) |
| VII | Domain rules do not depend on vendors | Pass | GitHub-specific request/response shape is isolated to an adapter layer; domain logic (link/approval/duplicate-prevention) has no GitHub-specific branching |
| VIII | Administrator-governed AI | N/A | The drafting-assistance sub-capability reuses 012, which is itself already administrator-governed; this feature adds no new AI governance surface |
| IX | Agents and skills are controlled capabilities | Pass | Reuses 012's fixed catalog as-is |
| X | Data changes are migration-first | Pass | 2 new tables + additive columns on `TaskGithubRef` via Alembic migration |
| XI | Security by default | Pass | FR-002 credential non-exposure; FR-008's mandatory policy-check is fail-closed by construction |
| XII | Auditability and traceability | Pass | FR-017 requires audit entries for every connect/link/creation action |
| XIII | i18n from first UI implementation | Pass | Connection/repository/issue UI text sourced from 005's translation catalog |
| XIV | Accessible light/dark UI | Pass | UI reuses 005's theme system |
| XV | Docker-first self-hosting | Pass | No new infra; GitHub calls are outbound HTTPS via existing `httpx` |
| XVI | Quality gates precede completion | Pass | Tests required per Testing Strategy below |
| XVII | Backward-compatible public contracts | Pass | New endpoints additive; 007's `TaskGithubRef` gains new nullable columns, not a breaking change to its existing shape |
| XVIII | Source-of-truth is explicit | Pass | FR-013 explicitly states Agenith Task remains source of truth; GitHub is a display/target, not authoritative |
| XIX | Storage is S3-compatible by contract | N/A | No file storage touched |
| XX | Documentation evolves with the system | Pass | This plan + data-model + contracts constitute required documentation |

**0 violations. No Complexity Tracking entries required.**

## Project Structure

### Documentation (this feature)

```text
specs/016-github-integration/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
└── tasks.md
```

### Source Code (repository root)

```text
apps/api/src/agenith/integrations/
└── github/
    ├── api/            # routes: connection connect/revoke, repository link/list, issue
    │                   # draft/create/list-for-task
    ├── application/     # connect_account.py, link_repository.py, request_issue_draft.py
    │                   # (calls 012), create_issue.py (calls 013's check_policy, then GitHub API),
    │                   # get_issue_status.py
    ├── domain/          # entities.py (GithubConnection, GithubRepositoryLink,
    │                   # TaskGithubRef-extension fields), errors.py (`NoRepositoryLinked`,
    │                   # `DuplicateIssueLink`, `GithubCallFailed`), github_client.py (httpx-based
    │                   # REST adapter, isolates all GitHub-specific request/response shape)
    └── infrastructure/  # models.py (2 tables + TaskGithubRef column additions), repository.py

apps/api/tests/integrations/github/

apps/api/migrations/versions/
└── <rev>_github_integration_tables.py

apps/web/src/features/integrations/github/
├── ConnectionPanel.tsx
├── RepositoryLinkSelector.tsx
├── IssueDraftReview.tsx
├── IssueStatusBadge.tsx
└── i18n/messages.ts
```

**Structure Decision**: One new backend submodule (`integrations/github`), matching
`ARCHITECTURE.md`'s reserved `integrations` module boundary, structured as a submodule to
accommodate PRD §19's stated future adapters (Azure DevOps/Jira/GitLab) without requiring a new
top-level module per vendor — each future adapter becomes its own submodule under `integrations/`.
`github_client.py` isolates all vendor-specific HTTP shape (Constitution VII), so `create_issue.py`
itself only knows "call the adapter, get back a normalized id/url/status."

## Testing Strategy

Per Constitution II/III/XI/XII and FR-002/FR-008/FR-011/FR-012, tests are required. Minimum
scenarios beyond standard positive-path CRUD:

1. **Credential non-exposure**: every read/list endpoint touching `GithubConnection` excludes the
   raw credential value (FR-002, SC-002, mirrors 010's precedent test).
2. **No-repository rejection**: draft/create attempts against an unlinked Project are rejected
   (FR-004).
3. **Draft assistance failure resilience**: a failed drafting request does not block manual
   title/body entry and submission (FR-007).
4. **Mandatory policy-check-before-creation**: a structural test confirms every issue-creation code
   path calls `check_policy()` before any GitHub API call (FR-008, SC-001).
5. **Approval-gated creation success**: an approved request results in a GitHub API call (mocked)
   and a populated `TaskGithubRef` (FR-009).
6. **Rejection produces no call**: a rejected request makes no GitHub API call, draft remains
   editable (FR-010).
7. **Clean failure on GitHub error**: a mocked GitHub API failure leaves no partial/orphaned
   `TaskGithubRef` row, Agenith state unchanged (FR-011, SC-004).
8. **Duplicate prevention**: a second creation attempt against an already-linked Task is rejected,
   not double-created (FR-012, SC-003).
9. **Revoked-credential clean failure**: issue creation against a revoked connection fails cleanly,
   existing links remain readable (FR-015).
10. **Tenant isolation**: non-enumerating denial for unauthorized connection/link/issue access
    (FR-016).
11. **Audit completeness**: every connect/link/creation action produces an audit entry (FR-017,
    SC-005).

## Complexity Tracking

*No violations — table omitted.*
