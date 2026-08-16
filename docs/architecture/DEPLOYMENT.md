# Deployment and Environment Strategy

## Environments

### development
Local developer environment; source mounts/hot reload allowed.

### staging
Integration environment used to validate merged development work and integration behavior.

### homologation
Release candidate environment designed to approximate production configuration closely.

### production
Versioned production images and production-only secrets/data.

## Suggested Git mapping

- `feature/*` -> local/development and PR
- `develop` -> staging
- `release/*` -> homologation
- tagged commit on `main` -> production

Promotion pipeline (feature 022): [`.github/workflows/release.yml`](../../.github/workflows/release.yml)
triggers on a pushed `vMAJOR.MINOR.PATCH` git tag — tagging on `main` IS the release action. It
builds `api`/`worker`/`web` images, runs [`security-scan.yml`](../../.github/workflows/security-scan.yml)
(dependency/secret/container scans) against them, requires an explicit human approval of
[`docs/operations/RELEASE-CHECKLIST.md`](../operations/RELEASE-CHECKLIST.md) (a required GitHub
Environment reviewer gate — Constitution II), and only then publishes to
`ghcr.io/<org>/agenith-{api,worker,web}:vX.Y.Z`. `main` is not itself an environment.

## Compose files

- `docker-compose.yml` — common/base
- `docker-compose.dev.yml`
- `docker-compose.staging.yml`
- `docker-compose.homolog.yml`
- `docker-compose.prod.yml`

Each remote environment must use isolated PostgreSQL, Redis, RustFS data and secrets.

## Production goals

- no source bind mounts;
- image tags, not mutable source state;
- database migration job/step;
- HTTPS at reverse proxy;
- health checks;
- restart policies;
- backup/restore runbook;
- minimum host ports exposed.

All of the above are implemented in [`docker-compose.prod.yml`](../../docker-compose.prod.yml) (feature 022):
- `api`/`worker`/`web` reference `${AGENITH_API_IMAGE}:${AGENITH_VERSION}` /
  `${AGENITH_WEB_IMAGE}:${AGENITH_VERSION}` — required env vars (`?set ...`), never `latest`
  (FR-011/SC-003). No `build:` context — the `!reset null` Compose merge directive removes the
  base `docker-compose.yml`'s `build:` block for these services, so the merged config has zero source
  bind mounts (verified by CI's `compose-prod-lint` job).
- A dedicated `migrate` service (`alembic upgrade head`, `restart: "no"`) runs once; `api`/`worker`
  only start once `migrate` reports `service_completed_successfully` (FR-003) — not an implicit
  side effect of API startup racing other replicas.
- Every service has a health check and `restart: unless-stopped`.
- No host ports are published by `docker-compose.prod.yml` itself — only a reverse proxy (run outside
  this Compose project, e.g. Caddy/Traefik/nginx) terminates TLS and is the single exposed host
  port (443), forwarding to `web`/`api` over the internal `agenith` network. This is the
  documented minimum-exposed-ports posture (FR-004): 443 on the reverse proxy, nothing else
  published to the host.
- Backup/restore runbook: [`docs/operations/BACKUP-RESTORE-RUNBOOK.md`](../operations/BACKUP-RESTORE-RUNBOOK.md).

### Clean-install procedure (FR-001)

1. Provision a server with Docker + Docker Compose installed. No source checkout is required for
   a pure image-based install — `docker-compose.yml`/`docker-compose.prod.yml` themselves are the only files
   needed (clone the release package, or copy just these two files plus your `.env`).
2. Supply environment configuration: copy `.env.prod.example` to `.env.prod`, fill in secrets
   (`POSTGRES_PASSWORD`, `RUSTFS_ACCESS_KEY`/`RUSTFS_SECRET_KEY`, `AI_CREDENTIAL_ENCRYPTION_KEY`,
   SMTP settings), set `AGENITH_API_IMAGE`/`AGENITH_WEB_IMAGE` to your ghcr.io repository and
   `AGENITH_VERSION` to the specific released tag (e.g. `v1.4.2`).
3. Configure your reverse proxy (outside this Compose project) to terminate TLS and forward to
   `web`/`api`.
4. Run:
   ```
   docker compose -f docker-compose.yml -f docker-compose.prod.yml --env-file .env.prod up -d
   ```
5. Confirm health: `GET https://<your-domain>/health/live` and `/health/ready`.

Zero source-code edits are required at any step (SC-001).
