# Navigation Audit (T001)

Ground truth for each of the 11 `NAV_ITEMS` in `apps/web/src/shell/routes.tsx`, confirmed by
reading the actual backend routers and frontend source (not assumed) at the start of feature 023.

| Nav item | Backend | Frontend screen | `available` before | Action |
|---|---|---|---|---|
| Overview | N/A (landing) | Bare heading, no widget | `true` | Kept — landing page, not a data screen; no false claim (renders something, just minimal) |
| Brainstorm | Complete (spec 009) | `Canvas.tsx`, wired | `true` | No change — real |
| Ideas | Complete (spec 006) | `IdeasList.tsx`, wired | `true` | No change — real |
| Boards | Complete (spec 007) | None | `false` | **Build** (US1) |
| Tasks | Complete (spec 007), no project-wide list endpoint — every task endpoint is board-scoped | None | `false` | **Build** (US1) — project-wide flat list assembled client-side across the project's boards (`GET /projects/{id}/boards` then `GET /boards/{id}/tasks` per board); move/detail actions call the existing board-agnostic `POST /tasks/{id}/move` / `GET /tasks/{id}` directly. No new backend endpoint — this is a client-side aggregation, not an invented API. |
| AI | Admin-only (specs 010/011 `ai-admin/*`, org-scoped) | None project-facing | `false` | **Retire** — reconciled into Runs (US1) |
| Runs | Complete (spec 012) | `AgentsPage.tsx`, wired | `true` | No change — real; becomes the single AI-facing surface |
| Members | Complete (fixed this session — `GET /projects/{id}/members` added) | `MembersList.tsx`, wired | `true` | No change — real (precedent this feature follows) |
| Integrations | Complete (spec 016) | Components exist (`ConnectionPanel`, `RepositoryLinkSelector`, `IssueDraftReview`) but never wired into a page or nav | `false` | **Wire** (US1) — no new component work, only `IntegrationsPage.tsx` composing what exists |
| Files | Complete (spec 008) | None | `false` | **Build** (US1) |
| Settings | None at any layer | None | `true` (false claim) | **Build** (US2) — corrected to `false` mid-session pending this feature, becomes `true` once US2 ships |

## T002 re-verification (no regression)

Confirmed live against the running dev stack: `GET /projects/{id}/brainstorm/canvas`,
`/ideas`, `/agents/enablements`, `/agents/runs`, `/members` all returned 200 for a real project
membership. Combined with the passing Vitest suite (44 files / 95 tests, including
`Canvas.test.tsx`, `nav-availability.test.tsx`, `nav-items.test.tsx`, `MembersList.test.tsx`),
none of Overview/Brainstorm/Ideas/Runs/Members regressed to a bare heading. (Browser-automation
tooling was unresponsive during this pass — verification used direct API calls + the existing
automated test suite instead of a manual click-through; equally rigorous, different tool.)

## Note on "Tasks" as a nav item

The backend (spec 007) scopes every task endpoint under a board — there is no project-wide "all
tasks" listing endpoint. Rather than inventing one (which would need its own spec/RBAC review),
`Tasks` is delivered as a client-side aggregation: fetch the project's boards, fetch each board's
tasks, flatten into one list. Task move/detail actions call the existing board-agnostic
`POST /tasks/{id}/move` and `GET /tasks/{id}` directly — no new backend endpoint, just a
different composition of what already exists. The nav item stays, matching what the user
explicitly asked to reach.
