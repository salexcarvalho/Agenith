# Contracts: Invitation Discovery & Tenancy Switcher

## `GET /invitations/mine`

Authenticated (any logged-in user). No path/query params.

**Response 200**:
```json
{
  "invitations": [
    {
      "id": "<uuid>",
      "project_id": "<uuid>",
      "project_name": "string",
      "suggested_role": "EDITOR",
      "proposed_at": "iso-datetime",
      "expires_at": "iso-datetime"
    }
  ]
}
```
Only `state='approved'` and unexpired invitations for the caller are included.

## `GET /projects/{project_id}/invitations/lookup?email=...`

**Authorization**: caller must hold `Capability.PROPOSE_INVITATION` on `project_id` (identical
gate to `POST /projects/{project_id}/invitations`).

**Responses**:
- `200 {"user_id": "<uuid>", "email": "string"}` — match found.
- `404` — no registered account with that email, OR caller has no Project membership at all
  (existing 404-not-403 IDOR convention).
- `403` — caller is a Project member but lacks `PROPOSE_INVITATION` (matches
  `POST /projects/{project_id}/invitations`'s own member-without-capability response exactly).

## `POST /projects/{project_id}/unarchive`

**Authorization**: caller must be `PROJECT_MANAGER` of `project_id` (identical gate to
`POST /projects/{project_id}/archive`).

**Response 200**: same `ProjectResponse` shape as `archive`, with `archived_at: null`.

## `GET /workspaces/{workspace_id}/projects?include_archived=true` (existing route, additive)

New optional query param `include_archived` (default `false`, preserves current behavior).
`ProjectResponse` gains `archived_at`. No breaking change (Constitution XVII).
