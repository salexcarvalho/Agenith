# Agenith

[![License: GPL v3](https://img.shields.io/badge/license-GPLv3-blue.svg)](LICENSE)

Agenith is an open-source, self-hosted project workspace that turns raw ideas into structured, trackable work: brainstorming, idea validation, boards, tasks, specs and GitHub issues, with AI assistance that a human always controls.

Portuguese version: [README.pt-BR.md](README.pt-BR.md).

## Why Agenith

Context for a project usually ends up scattered across chats, notes, boards and issue trackers. Agenith keeps the whole path in one place, from the first idea to the decision it produced and the task that came out of it, and keeps an auditable trail of who approved what.

The AI layer is **assistive, not autonomous**. It validates ideas, flags risks and gaps, improves writing, suggests titles, descriptions and solutions, reviews specifications and prepares integration artifacts. It does not create project tasks on its own and does not execute software development. AI proposes; a human decides.

Because it is self-hosted, your data, your files and your AI provider keys stay on infrastructure you control.

## Features

- Tenancy model: Organization > Workspace > Project, with RBAC, memberships and invitations.
- Ideas and brainstorm workspace, with AI analysis of boards and ideas.
- Idea specifications and task generation from approved specs.
- Boards, tasks, schedule fields and a Gantt view.
- File storage through an S3-compatible port (RustFS by default).
- AI Gateway with multiple providers, bring-your-own-key (BYOK), an administrator-managed model catalog, and usage and cost tracking.
- Agents, skills and runs, gated by an approval engine and project memory.
- GitHub integration: batch issue creation and inbound sync.
- Notification center (in-app, SMTP and push) and a mobile app (React Native + Expo).
- Internationalization, themes and Google social login.
- Optional observability profile (Prometheus, Grafana, OpenTelemetry Collector, Loki, Tempo).

## Quickstart

Requires Docker with Compose and `make`.

```bash
git clone https://github.com/salexcarvalho/Agenith.git
cd Agenith
cp .env.example .env
make dev-up
```

Then open the web app at http://localhost:5173. The API listens on port 8000. The `change-me` values in `.env.example` are for local development only; replace every secret before exposing an instance.

Stop everything with `make dev-down`. Optional metrics, tracing and dashboards:

```bash
docker compose -f docker-compose.yml -f docker-compose.observability.yml --profile observability up
```

See [`docs/architecture/OBSERVABILITY.md`](docs/architecture/OBSERVABILITY.md) for what each component does and the sensitive-data guarantees that apply either way.

## Screenshots

Screenshots are not published yet. They will be added here once the interface is captured for the public release.

## Architecture

Agenith is a **modular monolith** with asynchronous workers and explicit external adapters.

| Layer | Technology |
|---|---|
| API and worker | Python + FastAPI, Alembic migrations |
| Web | React + TypeScript + Vite |
| Mobile | React Native + Expo |
| Data | PostgreSQL, Redis |
| Object storage | RustFS behind an S3-compatible adapter |
| Notifications | In-app, SMTP and push adapters |
| AI | Multi-provider AI Gateway (BYOK, model catalog, usage and cost) |
| Infrastructure | Docker Compose for development, staging, homologation and production |

```text
agenith/
├── apps/        # api, web and mobile
├── packages/    # api-client, contracts, design-tokens
├── config/      # agent, skill, model and approval catalogs
├── docs/        # product, architecture, ADRs, operations
├── specs/       # feature specs (GitHub Spec Kit)
├── infra/       # infrastructure and observability
└── scripts/     # bootstrap, validation and backup drills
```

Read [`docs/architecture/ARCHITECTURE.md`](docs/architecture/ARCHITECTURE.md) and the ADRs in `docs/adr/` for the details. Features are specified with GitHub Spec Kit and developed with Claude Code; start at [`docs/START-HERE.md`](docs/START-HERE.md).

## Development

```bash
make lint       # ruff, mypy, eslint and tsc
make test       # backend, web and mobile test suites
make coverage   # same suites with the coverage floors enforced in CI
```

See [`CONTRIBUTING.md`](CONTRIBUTING.md), [`SECURITY.md`](SECURITY.md) and [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).

## License

Agenith is released under the [GNU General Public License v3.0](LICENSE).

The repository also contains [`LICENSE-COMMERCIAL-NOTICE.md`](LICENSE-COMMERCIAL-NOTICE.md), a draft placeholder about a possible separate commercial license. It is not a license grant: until the terms are finalized, only the GPLv3 applies.
