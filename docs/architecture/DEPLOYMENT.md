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

The exact CI promotion workflow will be specified separately. `main` is not itself an environment.

## Compose files

- `compose.yml` — common/base
- `compose.dev.yml`
- `compose.staging.yml`
- `compose.homolog.yml`
- `compose.prod.yml`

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
