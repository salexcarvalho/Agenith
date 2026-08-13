# Data Model: Foundation Monorepo & Infra

This feature introduces **no persisted business/domain entities** — Constitution X (migration-first,
PostgreSQL as system of record) applies to future specs' actual schema, not to this foundation.
What follows are the two non-persistent, in-memory shapes the spec's Key Entities section names,
documented for contract clarity, plus the migration scaffolding decision.

## Health Status (not persisted)

Returned by the API; never written to PostgreSQL/Redis/RustFS.

| Field | Type | Notes |
|---|---|---|
| `status` | `"ok" \| "degraded"` | `"ok"` only when all checked dependencies succeed |
| `checks` | object, one key per dependency (`database`, `redis`, `storage`) | present only on `/health/ready` |
| `checks.<dep>` | `"ok" \| "error"` | per-dependency result |

- `/health/live` returns only `{"status": "ok"}` — no dependency checks (FR-002).
- `/health/ready` returns `status` derived from the `checks` map — `"ok"` iff every check is
  `"ok"`, otherwise `"degraded"` (FR-003).

## Environment Configuration (not persisted)

Not a database row — the set of environment variables resolved by Compose + `--env-file` for a
given deployment target. Documented here only to fix vocabulary used consistently across
`compose.*.yml`, `.env.example`, and later specs.

| Variable | Required | Consumed by |
|---|---|---|
| `AGENITH_ENV` | yes | api, worker |
| `DATABASE_URL` | yes | api, worker |
| `REDIS_URL` | yes | api, worker |
| `RUSTFS_ENDPOINT`, `RUSTFS_BUCKET`, `RUSTFS_ACCESS_KEY`, `RUSTFS_SECRET_KEY` | yes | api |
| `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | yes | postgres |
| `AGENITH_API_PORT`, `AGENITH_WEB_PORT` | no (defaulted) | dev overlay only |

A variable marked "required" MUST fail Compose/app startup when absent (FR-010), per
`research.md`'s fail-fast decision — no code default may substitute a missing secret.

## Migration scaffolding

No domain tables exist yet. This feature only establishes the Alembic environment
(`apps/api/src/agenith/db/`, `alembic.ini`, `migrations/env.py`, `migrations/versions/`) so that
002+ specs add versioned migrations instead of bootstrapping tooling. No `versions/*.py` file with
real schema is created by this feature — an empty `versions/` directory with the wired environment
is the deliverable, consistent with FR-015 (no domain feature in this spec).
