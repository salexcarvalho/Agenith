# Seed Requirements — 001 Foundation Monorepo & Infra

Use this as source material for `/speckit.specify`; do not treat it as the generated SpecKit spec.

## Outcome

A contributor can clone the repository and start the minimal Agenith API/Web infrastructure with Docker Compose, with separate environment overlays and no source-code edits for configuration.

## Requirements

- monorepo structure matching architecture docs;
- FastAPI `/health/live` and `/health/ready`;
- React Web shell with localized Agenith title and light/dark/system theme;
- PostgreSQL, Redis, RustFS services;
- environment variables documented in `.env.example`;
- Docker Compose base + dev/staging/homolog/prod overlays;
- persistent volumes isolated by environment/deployment;
- structured backend logging foundation;
- CI skeleton for backend/web lint/test/build;
- no business feature beyond health/shell;
- mobile directory exists but mobile implementation is a later spec.

## Non-functional

- secrets not committed;
- health checks;
- deterministic/repeatable setup;
- Linux/VPS compatible;
- architecture does not introduce microservices.
