# Quickstart: Foundation Monorepo & Infra

Validates the acceptance scenarios in `spec.md` end-to-end. Run from repo root.

## Prerequisites

- Docker + Docker Compose plugin installed.
- No prior `.env` file (this validates a truly clean clone).

## 1. Bootstrap (validates US1 acceptance #1, SC-001)

```bash
cp .env.example .env
# edit .env: set POSTGRES_PASSWORD, RUSTFS_ACCESS_KEY, RUSTFS_SECRET_KEY to non-empty values
make dev-up
```

**Expected**: `docker compose ps` shows `postgres`, `redis`, `rustfs`, `api`, `web` all
`healthy`/`running` within a few minutes, with zero edits to any file under `apps/`, `packages/`,
or `config/`.

## 2. Liveness vs readiness (validates US1 acceptance #3–4, FR-002/003)

```bash
curl -s http://localhost:${AGENITH_API_PORT:-8000}/health/live
# -> {"status": "ok"}

curl -s -w '\n%{http_code}\n' http://localhost:${AGENITH_API_PORT:-8000}/health/ready
# -> {"status": "ok", "checks": {"database": "ok", "redis": "ok", "storage": "ok"}}
# -> 200

docker compose stop redis
curl -s -w '\n%{http_code}\n' http://localhost:${AGENITH_API_PORT:-8000}/health/ready
# -> checks.redis == "error", status == "degraded", HTTP 503

curl -s http://localhost:${AGENITH_API_PORT:-8000}/health/live
# -> still {"status": "ok"} — unaffected by the Redis outage

docker compose start redis
```

## 3. Web shell (validates US1 acceptance #2, FR-004/005/006, SC-005)

Open `http://localhost:${AGENITH_WEB_PORT:-5173}` in a browser:

- Confirm the shell renders the Agenith title and shows `API: ok`.
- Toggle the language control → confirm `en-US`/`pt-BR` strings switch, no untranslated string
  visible.
- Toggle the theme control → confirm light/dark switch; confirm it defaults to the OS preference
  on first load (test by changing OS theme before opening, if feasible).
- Stop the `api` container, reload the page → confirm the shell still renders and shows
  `API unavailable` rather than hanging or blank-screening.

## 4. Environment isolation (validates US2, FR-008/009, SC-002)

```bash
docker compose -f docker-compose.yml -f docker-compose.staging.yml --env-file .env.staging.example config
docker compose -f docker-compose.yml -f docker-compose.homolog.yml --env-file .env.homolog.example config
docker compose -f docker-compose.yml -f docker-compose.prod.yml --env-file .env.prod.example config
```

**Expected**: each rendered config shows distinct volume names/mounts, no `apps/*` source
bind-mount outside the dev overlay, and no application source file differs between the commands —
only the overlay file and env vars differ.

## 5. Missing secret fails fast (validates FR-010, Edge Cases)

```bash
# `env -u POSTGRES_PASSWORD` alone proves nothing: Compose still auto-loads `.env` from the
# working directory. Point it at an empty env file to actually exercise the missing-secret path.
docker compose --env-file /dev/null -f docker-compose.yml config
```

**Expected**: Compose refuses with an explicit `required variable ... is missing a value` error
naming the first unset guarded secret, not a silently empty password. Every secret in
`docker-compose.yml` carries the same `${VAR:?set VAR}` guard.

## 6. CI (validates US3, FR-013/014)

Open a trivial pull request (e.g., a comment-only change) against the integration branch.

**Expected**: the `api` and `web` CI jobs both run automatically and report pass; introduce a
deliberate lint error or a failing test locally on a throwaway branch to confirm the same jobs
report fail.

## Cleanup

```bash
make dev-down
```
