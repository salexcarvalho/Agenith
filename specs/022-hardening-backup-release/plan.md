# Implementation Plan: Hardening, Backup & Release

**Branch**: `022-hardening-backup-release` | **Date**: 2026-08-14 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/022-hardening-backup-release/spec.md`

## Summary

Operationalizes DEPLOYMENT.md's Production goals and SECURITY.md's Supply chain controls: a
production-hardened `docker-compose.prod.yml` (no bind mounts, migration job, HTTPS/reverse-proxy
guidance, restart policies — several already partially present, this feature completes the set),
documented/tested PostgreSQL and RustFS backup/restore procedures, a documented Redis recovery
posture, and a release pipeline extending the existing `.github/workflows/ci.yml` with dependency/
secret/container scanning, SemVer-tagged ghcr.io image publishing, a release checklist, and a
rollback procedure. This is the final feature in the roadmap — it does not add a domain module; it
completes the operational/deployment layer around everything 001-021 already designed.

## Technical Context

**Language/Version**: Python 3.13 (backend, unchanged) — this feature is primarily
infrastructure/CI/documentation work, not application code.

**Primary Dependencies**: No new Python/Node runtime dependencies. New CI-time tooling: a dependency
scanner (e.g., `pip-audit` for Python, `npm audit`already available via npm for Node), a secret
scanner (e.g., gitleaks-class tool), and a container scanner (e.g., a Trivy-class tool) — evaluated
in research.md against "already-available in GitHub Actions marketplace, no paid tier required for
this project's scale" per Constitution XV's self-hosting-friendly, low-friction bias.

**Storage**: No new PostgreSQL tables — this feature does not add application data, it documents and
scripts procedures against the existing PostgreSQL/RustFS/Redis stores.

**Testing**: A backup/restore drill script runnable in CI against ephemeral Postgres/RustFS
containers (mirrors the existing `ci.yml` service-container pattern), asserting restored-data
equivalence (FR-009, SC-002). Release-pipeline tests exercise the scan-blocks-on-critical-finding
behavior (FR-012, SC-004) using a deliberately vulnerable fixture dependency, not a real
vulnerability.

**Target Platform**: Linux server (Docker Compose) — production environment specifically; this
feature does not touch mobile or the dev/staging/homolog environments beyond what DEPLOYMENT.md
already established for them.

**Project Type**: Infrastructure/release-engineering feature — no new domain module, no frontend
work, extends `.github/workflows/`, `docker-compose.prod.yml`, and `docs/architecture/DEPLOYMENT.md`/
`SECURITY.md` plus new `scripts/backup/` and `scripts/restore/` operational scripts.

**Performance Goals**: No new performance target for application code. Backup procedure MUST
complete within an operationally reasonable window for a self-hosted deployment's expected data
volume — this feature does not set a numeric target (self-hosted scale varies too widely), but
requires the documented procedure to note expected scaling behavior (e.g., "backup time scales with
database size") rather than being silent on it.

**Constraints**: FR-002 (no source bind mounts in production) and FR-016 (health-check-gated
traffic routing) shape `docker-compose.prod.yml`'s structure directly. FR-010's cross-store consistency
boundary (Postgres vs. RustFS backup timing) shapes the documented backup procedure's ordering
recommendation. FR-013's explicit-waiver requirement shapes the scanning job's design — a scan
failure must be a reviewable gate, not an unconditional hard block with no override path.

**Scale/Scope**: This feature is scoped to production hardening/backup/release only — it does not
re-open or modify any RBAC, business-logic, or domain-module design from 003-021; it is purely the
operational layer around them (Assumptions).

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| # | Principle | Status | Notes |
|---|---|---|---|
| I | Spec-Driven Development mandatory | Pass | spec→clarify→plan sequence followed |
| II | Humans own project decisions | Pass | Image-versioning-scheme and registry decisions made via human AskUserQuestion (Clarifications) |
| III | Human-in-the-loop is a domain primitive | N/A | Not applicable — this feature is infrastructure, not a product action requiring approval |
| IV | Tenant and project isolation | N/A | Not touched — backup/restore operates on the whole database, not per-tenant; no cross-tenant behavior change |
| V | API-first architecture | N/A | No new product API — this feature is operational tooling |
| VI | Modular monolith before microservices | Pass | No new service introduced; production hardening keeps the existing single-API/single-worker topology |
| VII | Domain rules do not depend on vendors | Pass | Scanning tool choice (research.md) is CI tooling, not domain logic; swappable without touching `apps/api`/`apps/web` |
| VIII | Administrator-governed AI | N/A | No AI in this feature |
| IX | Agents and skills are controlled capabilities | N/A | Not applicable |
| X | Data changes are migration-first | Pass | FR-003/FR-015 reinforce migration-job discipline and reversibility classification, no schema change of its own |
| XI | Security by default | Pass | FR-012/FR-013 directly implement SECURITY.md's Supply chain controls |
| XII | Auditability and traceability | Pass | FR-014's release checklist and FR-011's SemVer/ghcr.io traceability make every production deployment attributable to a specific reviewed artifact |
| XIII | i18n from first UI implementation | N/A | No UI in this feature |
| XIV | Accessible light/dark UI | N/A | No UI in this feature |
| XV | Docker-first self-hosting | Pass | This entire feature is the direct fulfillment of Docker-first self-hosting's production-readiness requirement |
| XVI | Quality gates precede completion | Pass | Tests required per Testing Strategy below |
| XVII | Backward-compatible public contracts | N/A | No product API contract touched |
| XVIII | Source-of-truth is explicit | Pass | FR-008 explicitly reaffirms Redis's non-authoritative status in the backup context |
| XIX | Storage is S3-compatible by contract | Pass | FR-007's RustFS backup strategy operates through the existing `StoragePort`-compatible S3 interface, not a RustFS-specific mechanism where avoidable |
| XX | Documentation evolves with the system | Pass | This feature's primary deliverable IS documentation (procedures, checklist, DEPLOYMENT.md/SECURITY.md extensions) |

**0 violations. No Complexity Tracking entries required.**

## Project Structure

### Documentation (this feature)

```text
specs/022-hardening-backup-release/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
└── tasks.md
```

### Source Code (repository root)

```text
docker-compose.prod.yml                          # EXTENDED: migration job/step, tightened restart/healthcheck coverage, no-bind-mount confirmation (FR-002, FR-003)

scripts/backup/
├── backup_postgres.sh                     # NEW (FR-005)
└── backup_rustfs.sh                       # NEW (FR-007)

scripts/restore/
├── restore_postgres.sh                    # NEW (FR-006)
├── restore_rustfs.sh                      # NEW (FR-007)
└── verify_restore.sh                      # NEW (FR-009, comparison/verification step)

.github/workflows/
├── ci.yml                                 # UNCHANGED (existing lint/typecheck/test jobs)
├── security-scan.yml                      # NEW: dependency + secret + container scanning (FR-012, FR-013)
└── release.yml                            # NEW: SemVer tag trigger, build+publish to ghcr.io, release checklist gate (FR-011, FR-014)

docs/architecture/DEPLOYMENT.md            # EXTENDED: backup/restore runbook reference, release checklist reference (FR-005-FR-010, FR-014)
docs/architecture/SECURITY.md              # EXTENDED: scan-waiver procedure documented (FR-013)
docs/operations/                            # NEW directory
├── BACKUP-RESTORE-RUNBOOK.md               # NEW: full documented procedure (FR-005-FR-010)
├── RELEASE-CHECKLIST.md                    # NEW (FR-014)
└── ROLLBACK-PROCEDURE.md                   # NEW (FR-015)
```

**Structure Decision**: No new `apps/api/src/agenith/` module — this feature is entirely
infrastructure (Compose, CI workflows) and operational scripts/documentation, consistent with
`ARCHITECTURE.md` never having listed a "release" or "backup" domain module (this is deliberately
outside the modular-monolith's domain boundary, matching Constitution VI's monolith-vs-
infrastructure distinction). `scripts/backup/` and `scripts/restore/` are operator-invoked, not
application-invoked — they are not part of `apps/api`'s runtime.

## Testing Strategy

Per Constitution XI/XII/XV/XX and FR-005/FR-006/FR-009/FR-012/FR-013, tests are required. Minimum
scenarios beyond standard positive-path checks:

1. **Backup/restore round-trip correctness**: seed a test PostgreSQL instance with representative
   data across 003-021's tables, run `backup_postgres.sh`, restore into a fresh instance, run
   `verify_restore.sh` — expect full equivalence (FR-006, FR-009, SC-002).
2. **RustFS backup/restore round-trip**: seed a test RustFS bucket with representative objects
   across PRD §20's object types, back up, restore into a fresh bucket, verify byte-for-byte
   equivalence (FR-007, SC-002).
3. **Concurrent-write backup consistency**: run `backup_postgres.sh` against a database under
   simulated concurrent write load — expect a transactionally consistent snapshot, not a torn read
   (FR-005, Edge Cases).
4. **Migration-job-before-traffic**: verify the production Compose configuration's migration job
   completes (exit 0) before the `api` service's healthcheck can pass (FR-003, User Story 1
   scenario 3).
5. **No source bind mounts**: a structural test/lint over `docker-compose.prod.yml` confirming zero
   `volumes:` entries mount a host source path into a service (FR-002, SC-001-adjacent).
6. **Scan blocks on critical finding**: run the security-scan workflow against a fixture branch
   with a deliberately introduced known-critical dependency vulnerability — expect the release gate
   to fail (FR-012, SC-004).
7. **Waiver path works and is recorded**: apply a documented waiver to the fixture finding from
   scenario 6 — expect the gate to pass, with the waiver reason recorded in the workflow's output/
   artifact (FR-013, SC-005).
8. **Release produces correctly tagged, published image**: tag a test release `vX.Y.Z` on a test
   branch configuration — expect `release.yml` to produce images tagged `vX.Y.Z` published to
   ghcr.io (FR-011, SC-003).
9. **Rollback procedure produces a working previous version**: following `ROLLBACK-PROCEDURE.md`
   against a two-release test sequence — expect the previous versioned image redeployable without a
   new build (FR-015).

## Complexity Tracking

*No violations — table omitted.*
