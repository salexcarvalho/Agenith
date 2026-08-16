# Contracts: API-Frontend Parity Closeout

All eight endpoints below already exist and are tested; this feature adds no new route and no
response-shape change, with the single exception noted (approval cancellation authorization).

| # | Endpoint | Status | Frontend change |
|---|---|---|---|
| 1 | `POST /auth/logout-all` | Existing, client fn exists, no UI trigger | Add button only |
| 2 | `PATCH /workspaces/{workspace_id}/members/{user_id}` | Existing, no client fn | Add client fn + edit dialog |
| 3 | `PATCH /ideas/{idea_id}` | Existing, no client fn | Add client fn + edit form |
| 4 | `POST /ideas/{idea_id}/transition` | Existing, no client fn | Add client fn + transition control |
| 5 | `PATCH` / `DELETE /ideas/{idea_id}/comments/{comment_id}` | Existing, no client fn | Add client fns + author-gated controls |
| 6 | `PATCH` / `DELETE /tasks/{task_id}/comments/{comment_id}` | Existing, no client fn | Add client fns + author-gated controls |
| 7 | `POST /projects/{project_id}/approvals/requests/{request_id}/cancel` | Existing, but authorization too broad (see data-model.md finding) | Fix authorization (initiator-only, 403 otherwise) + add client fn + initiator-gated control |
| 8 | `DELETE /projects/{project_id}/memory/{record_id}` | Existing, no client fn | Add client fn + delete control |
| 9 | `GET /projects/{project_id}/memory/from/{source_project_id}` | Existing, no client fn | Add client fn + cross-project review UI |
| 10 | `GET /projects/{project_id}/ai/usage` | Existing, no client fn | Add client fn + new `ProjectUsageReport.tsx` |

Out of scope (explicitly, per spec Assumptions): a "my invitations" discovery endpoint and
email-based invitee lookup do not exist in the backend today and are not added by this feature.
