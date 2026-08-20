# API Contract — AI Board Analysis (029)

All routes require an authenticated session and project membership; capability checks
per route below. Errors follow the house shape `{"detail": {"error": {"code": ...}}}`.

## POST /projects/{project_id}/brainstorm/analyses

Trigger an analysis. Capability: `BRAINSTORM_CARD_EDIT`.

- 201 → `AnalysisResponse` (status `proposed` — the run is synchronous, mirroring 012)
- 400 `board_empty` — no cards on the canvas (FR-015)
- 400 `board_too_large` — more than 120 cards (research D3)
- 409 `analysis_running` — an analysis is already in flight (FR-020)
- 422 `no_model_configured` — Workspace has no enabled model (FR-016)
- 502 `provider_call_failed` — model call failed; analysis row is `failed` (edge case)

## GET /projects/{project_id}/brainstorm/analyses/current

The applicable proposal, if any. Capability: brainstorm read (project membership).

- 200 → `AnalysisResponse` (status `proposed`)
- 404 `not_found` — no applicable proposal

## GET /projects/{project_id}/brainstorm/analyses/{analysis_id}

Any analysis, terminal or not (history). Same read capability.

## PATCH /projects/{project_id}/brainstorm/analyses/{analysis_id}/groups/{group_id}

Rename a proposed group before applying (FR-005). Capability: `BRAINSTORM_CARD_EDIT`.

- Body: `{"name": "<1..200 chars>"}`
- 200 → updated group · 409 `analysis_not_applicable` if status ≠ proposed

## POST /projects/{project_id}/brainstorm/analyses/{analysis_id}/apply

Apply the proposal. Capability: `BRAINSTORM_CARD_EDIT` **at apply time** (FR-017).
Runs 013's policy check as INTERNAL_WRITE before any write (FR-010).

- Body: `{"entries": [{"entry_id": UUID, "resolution": "accepted"|"rejected"}] | null}`
  — `null`/omitted = accept every pending entry (US2 wholesale accept).
- 200 → `ApplyResponse { applied: [entry_id], rejected: [entry_id], skipped: [entry_id], analysis: AnalysisResponse }`
  — `skipped` = cards deleted since analysis (FR-012)
- 202 `blocked_pending_approval` → `{ approval_request_id }` — nothing written (FR-010)
- 409 `analysis_not_applicable` — status ≠ proposed (dismissed/superseded/applied)
- 404 on missing analysis or (capability-shielded) missing membership

## POST /projects/{project_id}/brainstorm/analyses/{analysis_id}/dismiss

Dismiss the whole proposal. Capability: `BRAINSTORM_CARD_EDIT`.

- 200 → `AnalysisResponse` (status `dismissed`; all pending entries `rejected`)

## AnalysisResponse

```json
{
  "id": "…", "status": "proposed", "run_id": "…",
  "triggered_by": "…", "created_at": "…",
  "groups": [
    { "id": "…", "name": "Viable", "position": "…", "lane_id": null,
      "entries": [
        { "id": "…", "card_id": "…", "justification": "…", "resolution": "pending" }
      ] }
  ]
}
```

## Web (feature-oriented React)

- Brainstorm board gains an "Analyze board" action (visible with capability) and a
  proposal review overlay: groups with editable names, per-card justification,
  accept-all / per-card accept-reject / dismiss. All strings in `pt-BR` + `en-US`.
- Blocked apply renders the standard approval-pending state used elsewhere (013 UI).
