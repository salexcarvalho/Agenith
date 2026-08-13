# CLAUDE.md — Agenith

## Mission
Build Agenith according to the product documentation, architecture decisions and SpecKit artifacts. Do not infer a different product direction when a decision already exists.

## Mandatory reading before significant work
1. `docs/START-HERE.md`
2. `.specify/memory/constitution.md`
3. Relevant `specs/<feature>/` artifacts
4. Relevant ADRs in `docs/adr/`

## Product invariants
- AI is assistive, not autonomous task creation or autonomous software development.
- Human approval is a first-class domain concept.
- Project memory is isolated by default.
- Organization > Workspace > Project is the tenancy hierarchy.
- Agenith is the task source of truth in the initial GitHub integration.
- Users may choose only AI models enabled by an administrator-managed catalog.
- External providers are always behind ports/adapters.
- RustFS must be accessed through an S3-compatible storage adapter.
- UI must support `pt-BR` and `en-US` from the beginning.
- Light and dark themes are mandatory.

## Architecture
- Modular monolith first; extract services only when justified by measurable operational need.
- Backend: FastAPI modular boundaries: api/application/domain/infrastructure.
- Frontend: feature-oriented React/TypeScript.
- Mobile: React Native + Expo, using the same public API contracts.
- PostgreSQL is the system of record; Redis is not a source of truth.
- Side effects and external calls must be auditable and retry-safe where applicable.

## Development workflow
- Do not implement a feature without a current SpecKit spec/plan/tasks set.
- Clarify ambiguous requirements before implementation.
- Update docs/ADRs when architecture changes.
- Never silently weaken RBAC, approval or audit rules to simplify implementation.
- Keep controllers/routes thin; business rules belong in domain/application services.
- Use migrations for schema changes.
- Prefer API contracts and generated clients over duplicated request/response types.

## Quality gates
Before declaring work complete:
- backend tests pass
- frontend tests/typecheck pass
- lint/format pass
- security-sensitive changes receive security review
- RBAC tests cover allowed + denied paths
- i18n keys have `pt-BR` and `en-US`
- relevant docs/spec artifacts are updated

## Human control
Never automate a destructive/external action merely because the model suggests it. Respect approval policies and explicit user intent.
