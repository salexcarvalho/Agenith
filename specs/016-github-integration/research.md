# Research: GitHub Integration

## Decision 1: Direct `httpx` calls to GitHub's REST API, no GitHub SDK dependency

**Decision**: `github_client.py` makes plain JSON HTTP calls to GitHub's REST API via the existing
`httpx` dependency — no `PyGithub` or similar SDK is introduced.

**Rationale**: GitHub's REST API is a well-documented plain JSON API; this feature's needs
(create issue, read issue status, list repositories) are a handful of simple calls, not requiring
an SDK's full surface. Consistent with Constitution VII (no vendor SDK inside domain — an SDK
dependency would also make the adapter-isolation boundary less clean than plain HTTP calls behind a
narrow interface) and the codebase-wide "no new dependency unless genuinely needed" precedent.

**Alternatives considered**: `PyGithub` (official-adjacent Python SDK) — rejected as unnecessary
weight for this feature's narrow call surface, and as working against rather than with Constitution
VII's vendor-isolation intent (an SDK's own object model would naturally leak vendor-specific shape
further into the codebase than a narrow hand-written adapter does).

## Decision 2: Credential encryption reuses 010's `cryptography`/Fernet mechanism

**Decision**: `GithubConnection.encrypted_value` uses the same Fernet wrapper 010 built
(`ai/infrastructure/encryption.py`), imported as a shared utility rather than reimplemented.

**Rationale**: 010 already solved credential encryption correctly and audited it (010's own security
checklist, 8/8 resolved); reusing it avoids a second parallel implementation of a security-critical
primitive with its own audit burden. `cryptography` is already a dependency (010 added it) — no new
package.

**Alternatives considered**: A GitHub-specific encryption wrapper — rejected as unjustified
duplication; the encryption need (reversible symmetric encryption of a secret string) is identical
to 010's, not GitHub-specific.

## Decision 3: Issue creation is a single synchronous request; failure leaves zero partial state

**Decision**: `create_issue.py` performs, in order: (1) validate repository link and no existing
active `TaskGithubRef` (FR-012), (2) call `check_policy()` (FR-008), (3) if approved, call
GitHub's API, (4) only on GitHub API success, write the `TaskGithubRef` update. If step 3 fails, no
write happens in step 4 — the function returns an error, and no partial `TaskGithubRef` row exists
(human-confirmed synchronous model).

**Rationale**: This ordering makes FR-011's "no corruption on outage" guarantee simple to reason
about and test — the database write only happens after the external call's success is confirmed,
so there is no window where a half-written state could exist. A future retry (after a failure) is
just re-running the same function, which is itself idempotent up to GitHub's own issue-creation
semantics (a fresh attempt would create a new issue on GitHub if retried after a failure that
occurred before GitHub processed it — this feature does not attempt distributed-transaction-style
exactly-once guarantees, which is a reasonable limit given the synchronous, non-worker scope
human-confirmed for this feature).

**Alternatives considered**: A two-phase approach with a pre-created "pending" `TaskGithubRef` row
before the GitHub call, updated after — rejected as introducing exactly the partial-state risk
FR-011 exists to prevent (a "pending" row still needs cleanup logic if the call fails, adding
complexity without a corresponding acceptance-criteria requirement for it).

## Decision 4: Submodule structure (`integrations/github/`), not a top-level module

**Decision**: GitHub-specific code lives at `apps/api/src/agenith/integrations/github/`, following
the standard `api/application/domain/infrastructure` layout within that submodule.

**Rationale**: `integrations` is already named in `ARCHITECTURE.md` as the module for external
vendor connectors. PRD §19 explicitly names future adapters (Azure DevOps, Jira, GitLab) — a
submodule-per-vendor structure accommodates that future growth without requiring a new top-level
module or `ARCHITECTURE.md` change per vendor, unlike 015's situation (which had no existing home at
all).

**Alternatives considered**: A flat `integrations/` module with GitHub-specific files mixed at the
top level — rejected as not scaling cleanly to the explicitly-planned future multi-vendor reality.
