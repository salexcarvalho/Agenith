# Agenith

Agenith is an open-source, self-hosted project workspace for brainstorming, ideas, boards, tasks and human-controlled AI assistance.

The AI layer is **assistive, not autonomous**: it validates ideas, identifies risks and gaps, improves writing, suggests titles/descriptions/solutions, reviews specifications and prepares integration artifacts. It does not autonomously create project tasks or execute software development.

## Foundation stack

- Python + FastAPI
- React + TypeScript + Vite
- React Native + Expo
- PostgreSQL + Redis
- RustFS behind an S3-compatible storage port
- In-app + SMTP + push notification adapters
- Multi-provider AI Gateway with BYOK and administrator-managed model catalog
- Docker Compose across development, staging, homologation and production
- GitHub Spec Kit + Claude Code for development

## Running

```
docker compose up
```

Core services (API, worker, web, Postgres, Redis, RustFS) run fully functional with no further
setup. Optional metrics/tracing/dashboards (Prometheus, Grafana, OpenTelemetry Collector, Loki,
Tempo) can be added with zero application code changes:

```
docker compose -f docker-compose.yml -f docker-compose.observability.yml --profile observability up
```

See [`docs/architecture/OBSERVABILITY.md`](docs/architecture/OBSERVABILITY.md) for what each
component does and the sensitive-data guarantees that apply either way.

See [`README.pt-BR.md`](README.pt-BR.md) and [`docs/START-HERE.md`](docs/START-HERE.md).
