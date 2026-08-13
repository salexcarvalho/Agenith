# Running Agenith per Environment

Complements `docs/architecture/DEPLOYMENT.md` (environment strategy) with the concrete commands
introduced by `001-foundation-monorepo-infra`.

## Development

```bash
cp .env.example .env
# edit .env with local values
make dev-up
```

Uses `compose.yml` + `compose.dev.yml`, source bind-mounts, default (unprefixed) volume names.

## Staging / Homologation / Production

Each remote environment has its own environment file (copied from the repo's example, never
committed) and its own named volumes — see `compose.staging.yml`, `compose.homolog.yml`,
`compose.prod.yml` for the exact `postgres_data`/`redis_data`/`rustfs_data` volume names per
environment.

```bash
# staging
cp .env.staging.example .env.staging   # fill in real values, keep out of git
docker compose -f compose.yml -f compose.staging.yml --env-file .env.staging up -d

# homologation
cp .env.homolog.example .env.homolog
docker compose -f compose.yml -f compose.homolog.yml --env-file .env.homolog up -d

# production
cp .env.prod.example .env.prod
docker compose -f compose.yml -f compose.prod.yml --env-file .env.prod up -d
```

No overlay other than `compose.dev.yml` mounts application source — staging/homolog/prod run the
built images only. Missing a required secret (`POSTGRES_PASSWORD`, `RUSTFS_ACCESS_KEY`,
`RUSTFS_SECRET_KEY`, `DATABASE_URL`, etc.) fails Compose startup with an explicit error naming the
missing variable; there is no default/blank fallback for secrets.

## Rendering a merged config without starting anything

```bash
docker compose -f compose.yml -f compose.<overlay>.yml --env-file .env.<env> config
```

Useful to confirm volume isolation and the absence of source bind-mounts before applying.
