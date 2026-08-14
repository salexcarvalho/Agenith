# Arquitetura do Agenith

## Architectural style

Agenith starts as a **modular monolith** with asynchronous workers and explicit external adapters.

```mermaid
flowchart TB
    W[React Web] --> API[FastAPI]
    M[React Native / Expo] --> API
    API --> AUTH[Identity / RBAC]
    API --> CORE[Projects / Ideas / Boards / Tasks]
    API --> AG[Agents / Skills / Approvals / Runs]
    API --> AIG[AI Gateway]
    API --> INT[Integration Hub]
    API --> NOTIF[Notification Module]
    API --> DB[(PostgreSQL)]
    API --> REDIS[(Redis)]
    API --> STORE[StoragePort]
    STORE --> RUST[(RustFS S3)]
    AG --> WORKER[Worker]
    WORKER --> AIG
    WORKER --> INT
    WORKER --> NOTIF
    AIG --> OPENAI[OpenAI]
    AIG --> ANTH[Anthropic]
    AIG --> GEM[Gemini]
    AIG --> NV[NVIDIA]
    INT --> GH[GitHub]
```

## Deployable units

- `agenith-api`
- `agenith-web`
- `agenith-worker`
- `postgres`
- `redis`
- `rustfs`
- reverse proxy (production/staging/homologation profile)
- optional observability stack

Mobile is built/distributed separately and consumes the public API.

## Backend module boundaries

```text
identity
organizations
workspaces
projects
memberships
ideas
brainstorm
boards
tasks
comments
files
ai
agents
approvals
speckit
integrations
notifications
audit
activity
```

Each substantial module follows:

```text
api/            HTTP/WebSocket adapters
application/    use cases / orchestration
domain/         entities, value objects, policies
infrastructure/ persistence/provider adapters
```

## Cross-cutting rules

- no direct vendor SDK inside domain;
- authorization enforced at use-case boundary and query/mutation boundary;
- idempotency for retryable external writes;
- correlation IDs across API, worker, run and integration logs;
- outbox/event approach should be considered for reliable cross-boundary side effects once those workflows are implemented;
- all timestamps stored UTC, rendered in user timezone.

## Implementation notes

- `StoragePort` (diagram node `STORE`) is implemented as `agenith.storage.port.StoragePort`
  (`apps/api/src/agenith/storage/port.py`), a structural `Protocol`; the RustFS-facing adapter is
  `agenith.storage.s3_adapter.S3StorageAdapter`, built on `boto3`'s S3-compatible client (`001-foundation-monorepo-infra`).

## Realtime

Start with WebSocket/SSE only where UX needs it (board updates, notifications, run progress). Do not force every module into realtime semantics.

## Service extraction triggers

A module may become a service only if one or more exist:
- independent scaling requirements;
- isolation of high-risk workloads;
- significantly different runtime needs;
- independent deployment/ownership requirement;
- measurable contention inside monolith.

Until then, keep transactional simplicity.
