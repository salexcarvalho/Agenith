# Contract: Health Endpoints

Backend HTTP contract this feature introduces. No other endpoint is added by this feature (FR-015).

## `GET /health/live`

Purpose: process-alive signal only (FR-002). Never checks PostgreSQL/Redis/RustFS.

**Response 200**
```json
{ "status": "ok" }
```

There is no non-200 response for this endpoint while the process is running — that is the point
of a liveness check.

## `GET /health/ready`

Purpose: dependency-reachability signal (FR-003).

**Response 200** — all dependencies reachable
```json
{
  "status": "ok",
  "checks": { "database": "ok", "redis": "ok", "storage": "ok" }
}
```

**Response 503** — one or more dependencies unreachable
```json
{
  "status": "degraded",
  "checks": { "database": "ok", "redis": "error", "storage": "ok" }
}
```

The failing dependency is always identifiable from `checks` (spec Edge Cases: "reports failure
identifying which dependency is unavailable").

## Consumer contract (Web shell, FR-004)

The Web shell calls `GET /health/live` on load and renders:

- `"API: ok"` (or localized equivalent) when the call succeeds with `status: "ok"`.
- `"API unavailable"` (or localized equivalent) when the call fails (network error, timeout, or
  non-200) — the shell itself MUST still render (spec Edge Cases).

The shell does not call `/health/ready` — that endpoint is an operational/Compose-healthcheck
contract, not a UI-facing one, per spec scope (US1 acceptance #2 only requires the liveness
status).
