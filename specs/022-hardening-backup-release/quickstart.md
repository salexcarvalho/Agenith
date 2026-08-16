# Quickstart: Hardening, Backup & Release

## Prerequisites

- 001's base Compose stack functional. A test/ephemeral PostgreSQL and RustFS instance for backup/
  restore drills (no production data used in validation).

## Validation Scenario 1 — Clean-server install (User Story 1)

1. On a fresh test host with only Docker/Compose installed, clone the release package (or a tagged
   checkout) and supply required environment variables per documentation.
2. Run `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d`.
3. Confirm all services (postgres/redis/rustfs/api/worker/web) reach healthy state with zero source
   edits (FR-001).
4. Inspect `docker-compose.prod.yml` — confirm no `volumes:` entry mounts a host source path (FR-002).
5. Confirm the migration job/step completed (exit 0) before `api` began serving (FR-003).

## Validation Scenario 2 — Backup and restore drill (User Story 2)

1. Seed a test instance with representative data (an Organization, Workspace, Project, Ideas,
   Tasks, an uploaded file).
2. Run `backup_postgres.sh` and `backup_rustfs.sh`.
3. Provision a fresh PostgreSQL/RustFS pair; run `restore_postgres.sh` and `restore_rustfs.sh`.
4. Run `verify_restore.sh` — expect all comparisons to pass (FR-006, FR-007, FR-009).
5. Confirm `BACKUP-RESTORE-RUNBOOK.md` documents Redis's non-authoritative recovery posture
   (FR-008) and the Postgres/RustFS timing consistency boundary (FR-010).

## Validation Scenario 3 — Release with security gating (User Story 3)

1. On a test branch, introduce a deliberately vulnerable fixture dependency (not a real
   vulnerability affecting Agenith).
2. Tag a test release `vX.Y.Z-test`; confirm `security-scan.yml` reports the known-critical finding
   and `release.yml`'s promotion gate fails (FR-012, SC-004).
3. Add a `security-waivers.yml` entry for the fixture finding with a reason/approver; re-run —
   confirm the gate now passes, with the waiver visible in the workflow output (FR-013, SC-005).
4. Confirm `release.yml` published images tagged `vX.Y.Z-test` to ghcr.io (FR-011, SC-003).
5. Follow `RELEASE-CHECKLIST.md` end-to-end for this test release — confirm every item is
   addressed before promotion (FR-014).
6. Follow `ROLLBACK-PROCEDURE.md` to redeploy the previous versioned image — confirm it succeeds
   without a new build (FR-015).

## Expected Outcome

All scenarios pass with zero source-code edits required for clean install, a fully verified backup/
restore round trip, and a release pipeline that provably blocks on unwaived critical findings while
producing traceable, versioned, ghcr.io-published images.
