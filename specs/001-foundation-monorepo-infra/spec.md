# Feature Specification: Foundation Monorepo & Infra

**Feature Branch**: `001-foundation-monorepo-infra`

**Created**: 2026-08-13

**Status**: Draft

**Input**: User description: "Foundation técnica do Agenith baseada em specs/001-foundation-monorepo-infra/spec-seed.md: monorepo, shells mínimos API/Web, PostgreSQL, Redis, RustFS, Compose por ambiente, health/logging, env e CI foundation. Sem autenticação, RBAC funcional, ideias, tasks, agentes runtime, GitHub ou mobile funcional."

## Clarifications

### Session 2026-08-13

- Q: Quando o stack sobe em staging/homologation/production, como os secrets chegam ao ambiente? → A: Arquivo `.env` próprio por ambiente (fora do repo), carregado pelo Compose via `--env-file`; nenhum mecanismo novo nesta feature.
- Q: O shell Web deve fazer alguma chamada real à API nesta feature, ou ficam totalmente desacoplados? → A: Web shell chama `/health/live` da API e exibe o status na tela, provando o contrato de rede mínimo.
- Q: Esta feature precisa configurar branch protection (gate bloqueante de merge), ou só garantir que o CI roda e reporta pass/fail? → A: Só reportar pass/fail; branch protection é configuração de repositório, fora do escopo de código desta spec.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Clone and start the stack locally (Priority: P1)

A contributor clones the repository and starts the minimal Agenith stack (API, Web, PostgreSQL, Redis, RustFS) on their local machine using Docker Compose, without editing any source file to make it run.

**Why this priority**: Nothing else in the roadmap can proceed until a contributor can reliably get a working environment. This is the entry point for every future spec.

**Independent Test**: Can be fully tested by cloning the repo on a clean machine, copying `.env.example` to `.env`, running the documented Compose command, and confirming the API and Web shells respond.

**Acceptance Scenarios**:

1. **Given** a clean checkout of the repository and Docker installed, **When** the contributor copies `.env.example` to `.env` and runs the documented development Compose command, **Then** PostgreSQL, Redis, RustFS, API and Web all reach a running/healthy state without any source-code edit.
2. **Given** the stack is running, **When** the contributor opens the Web shell in a browser, **Then** the Agenith shell loads showing a localized title, a working light/dark theme toggle, and the live status of the API obtained by calling the API's liveness endpoint.
3. **Given** the stack is running, **When** the contributor requests the API's liveness endpoint, **Then** it responds success without depending on PostgreSQL/Redis/RustFS availability.
4. **Given** the stack is running, **When** the contributor requests the API's readiness endpoint, **Then** it reports success only if PostgreSQL, Redis and RustFS are all reachable, and reports failure if any one of them is not.

---

### User Story 2 - Run the same stack across environments without editing source (Priority: P2)

An operator runs the same container images against development, staging, homologation and production configuration using environment-specific Compose overlays and environment variables only.

**Why this priority**: The product's stated deployment goal is Docker Compose promotion across environments without source edits. Validating this early avoids rework once real features exist.

**Independent Test**: Can be fully tested by rendering the merged Compose configuration for each environment overlay and confirming each environment resolves to isolated data volumes, isolated secrets, and environment-appropriate settings (e.g., no source bind-mounts outside development) without changing any application file.

**Acceptance Scenarios**:

1. **Given** the base Compose file and an environment overlay (dev/staging/homolog/prod), **When** the merged configuration is rendered, **Then** each environment resolves to its own isolated persistent volumes for PostgreSQL, Redis and RustFS.
2. **Given** the staging, homologation or production overlay, **When** the merged configuration is rendered, **Then** it contains no local source bind-mounts (bind-mounts are permitted only in the development overlay).
3. **Given** a required secret (e.g., database password, RustFS keys) is missing from the environment, **When** the stack is started, **Then** startup fails with a clear error instead of silently using a default/blank credential.

---

### User Story 3 - Trust automated checks before merging (Priority: P3)

A contributor pushes a change and relies on continuous integration to automatically verify that the backend and web shell still lint, type-check, test and build correctly before the change can be merged.

**Why this priority**: Establishes the quality gate baseline every later feature spec will depend on. Lower priority than a working local stack because CI enforces quality on top of a foundation that must exist first.

**Independent Test**: Can be fully tested by opening a pull request with a trivial change and confirming CI runs backend lint/tests and web build/type-check automatically and reports pass/fail status on the pull request.

**Acceptance Scenarios**:

1. **Given** a pull request against the integration branch, **When** CI runs, **Then** it executes backend lint and automated tests and reports a pass/fail result.
2. **Given** a pull request against the integration branch, **When** CI runs, **Then** it executes the web shell's type-check and build and reports a pass/fail result.
3. **Given** a change that breaks backend lint, backend tests, or the web build, **When** CI runs, **Then** the pull request shows a failing status.

---

### Edge Cases

- What happens when a required environment variable (secret or connection value) is absent at startup? Startup MUST fail with an explicit error identifying the missing variable, not proceed with an empty/default credential.
- How does the system behave when PostgreSQL, Redis, or RustFS is temporarily unavailable after the stack was already healthy? The readiness endpoint MUST reflect the outage; the liveness endpoint MUST remain unaffected by dependency outages.
- What happens if a contributor's browser locale is neither `en-US` nor `pt-BR`? The Web shell MUST fall back to a defined default locale rather than failing to render.
- What happens when the same Compose stack is started twice on the same host without changing ports? Startup MUST fail with a clear port-conflict error rather than silently reusing another stack's containers.
- What happens when the Web shell loads but the API's liveness endpoint is unreachable? The Web shell MUST render its own shell content regardless and display a clear "API unavailable" status rather than failing to render or hanging indefinitely.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The repository MUST provide a monorepo layout with separate API, Web and Mobile application directories, and shared package directories, matching the module boundaries already recorded in the architecture documentation.
- **FR-002**: The system MUST expose an API liveness check that reports success as long as the API process itself is running, independent of PostgreSQL/Redis/RustFS availability.
- **FR-003**: The system MUST expose an API readiness check that reports success only when PostgreSQL, Redis and RustFS are all reachable, and reports a non-success result identifying which dependency is unavailable otherwise.
- **FR-004**: The Web application MUST render a minimal shell displaying the product name, with no functional product feature (no ideas/boards/tasks/auth) beyond the shell itself. The shell MUST call the API's liveness endpoint and display the resulting status (available/unavailable), proving the minimum Web-to-API network contract without depending on it for anything else in this feature.
- **FR-005**: The Web shell MUST support `en-US` and `pt-BR`, selecting a sensible default from the browser locale, with all shell-visible strings sourced from a localization layer rather than hardcoded in a single language.
- **FR-006**: The Web shell MUST support switching between light and dark presentation, defaulting to the system/OS preference when available.
- **FR-007**: The system MUST provide containerized services for PostgreSQL, Redis and RustFS as part of the local/deployable stack.
- **FR-008**: The system MUST provide a base Docker Compose definition plus separate overlays for development, staging, homologation and production, where only the development overlay mounts local source code.
- **FR-009**: Each environment (development, staging, homologation, production) MUST use isolated persistent data volumes; environments MUST NOT share PostgreSQL, Redis or RustFS data.
- **FR-010**: The system MUST fail startup with an explicit error when a required secret or connection environment variable is missing, rather than starting with an empty or default credential. Each deployment environment (development/staging/homologation/production) supplies its own environment file (not committed to the repository) loaded by Compose; this feature introduces no additional secret-management mechanism beyond environment files.
- **FR-011**: The repository MUST document every environment variable required to run the stack in a committed example file, without committing any real secret value.
- **FR-012**: The backend MUST emit structured (machine-parseable) logs rather than unstructured plain-text prints, as the logging foundation for later observability work.
- **FR-013**: Continuous integration MUST automatically run, on every pull request, backend lint and backend automated tests, and report pass/fail status.
- **FR-014**: Continuous integration MUST automatically run, on every pull request, the Web application's type-check and build, and report pass/fail status. Configuring repository branch protection to block merges on a failing status is a repository-configuration concern outside this feature's code scope; this feature is only responsible for CI running and reporting the result.
- **FR-015**: This feature MUST NOT introduce user authentication, functional RBAC/authorization, ideas, boards/tasks, runtime agent execution, GitHub integration, or a functional mobile application; the Mobile directory MAY exist as a placeholder only.
- **FR-016**: The monorepo structure and environment configuration MUST NOT require any application source-code edit to move the same build from one environment to another; only environment variables and the chosen Compose overlay may differ.

### Key Entities

This feature introduces no product/domain data entities (no persisted business records). It introduces only infrastructure-level configuration surfaces:

- **Environment Configuration**: The set of environment variables and Compose overlay for a given deployment target (development/staging/homologation/production); has no business meaning beyond configuring infrastructure.
- **Health Status**: The liveness/readiness state reported by the API, reflecting process health and dependency reachability; not a persisted record.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A contributor with Docker installed can go from a clean repository clone to all stack components reporting healthy in under 10 minutes, with zero source-code edits.
- **SC-002**: 100% of environment-specific configuration differences (development/staging/homologation/production) are expressed through environment variables and Compose overlays, with zero application source-code differences between environments.
- **SC-003**: Every pull request against the integration branch receives an automated pass/fail signal for backend and web checks without any manual step, within the CI provider's normal run time.
- **SC-004**: When any one dependency (PostgreSQL, Redis or RustFS) is stopped, the readiness check reflects the outage within one check interval, while the liveness check continues reporting the process as alive.
- **SC-005**: The Web shell renders correctly in both `en-US` and `pt-BR`, and in both light and dark presentation, with no hardcoded shell string left untranslated.

## Assumptions

- "Contributor"/"operator" in this spec refers to a developer or self-hoster setting up Agenith, not an end product user; this feature has no end-user-facing product functionality.
- The mobile application directory may exist as a non-functional placeholder; mobile implementation is scoped to a later spec (per the spec backlog).
- Dependency/secret scanning in CI, deeper i18n coverage beyond the shell, and production reverse-proxy/TLS setup are explicitly out of scope for this feature and are deferred to later specs (i18n/theme, hardening/release) per the spec backlog and roadmap.
- "System/OS theme preference" means following the operating system's light/dark signal when the platform/browser exposes it; no separate user preference persistence is required in this feature (that belongs to identity/account settings, a later spec).
- CI's "integration branch" is the branch defined in the project's branching strategy as the target for merged development work, not `main` itself.
