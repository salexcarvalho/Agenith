# Research: Workspace Navigation & Visual Structural Review

## Decision: Avatar storage lives in `identity`, reusing the existing `StoragePort`

**Decision**: Add a `UserProfile`/`user_profiles` table owned by the `identity` module. Avatar
upload/replace/delete goes through the same `StoragePort` (S3-compatible, Constitution XIX)
feature 008 already uses — not through the `files` module's `FileAttachment` entity.

**Rationale**: `FileAttachment` is project-scoped by design (every row has a required
`project_id`, RBAC-checked via project membership). Forcing a nullable `project_id` onto it to
support user-owned avatars would weaken an invariant the Files feature (spec 008) relies on
elsewhere. The `StoragePort` interface is already generic (put/get/presign by object key) — any
module is meant to depend on it directly, per Constitution VII's ports/adapters principle. A
sibling table keeps `identity`'s core `User` entity (feature 002, authentication-critical) lean
and unchanged.

**Alternatives considered**:
- Reuse `FileAttachment` with nullable `project_id` — rejected, pollutes an existing invariant.
- New standalone storage adapter for avatars — rejected, duplicates the S3-compatible port
  Constitution XIX already mandates be singular.
- Store avatar as a data URI in `users` table — rejected, defeats the point of object storage and
  bloats the identity table used on every authenticated request.

## Decision: "AI" nav item retires; `Runs` becomes the single project-facing AI surface

**Decision**: Remove the `AI` entry from `NAV_ITEMS`. No new screen is built for it. The existing
`Runs` screen (spec 012's `AgentsPage`: catalog, start run, run timeline) is the one place a
project member interacts with AI inside a project.

**Rationale**: Confirmed by direct inspection this session — `AgentsPage` already covers agent
catalog browsing, enabling agents, starting runs, and viewing run timelines and memory. Building
a second, separate "AI" screen would either duplicate that surface or leave two entry points to
the same underlying capability, which contradicts FR-002's rule that a nav item may only exist if
something distinct and real backs it.

**Out of scope, explicitly**: The organization-level `ai-admin/*` panels (provider catalog,
pricing metadata, usage dashboard from specs 010/011) are a different, org-admin concern reachable
elsewhere in the product — unaffected by this decision, not touched by this feature.

**Alternatives considered**:
- Build a distinct project-level "ask AI" chat surface — rejected per this session's
  clarification: no evidence this is a real, separately-valuable capability beyond what Runs
  already exposes; would be scope invention without a user-validated need.

## Correction (found during implementation): project rename already existed

**What research.md originally said**: "Add `PATCH /projects/{project_id}`... mirrors the existing
workspace-rename endpoint" — treated as net-new work, and spec.md's FR-008a required it.

**What's actually true**: `PATCH /projects/{project_id}` already exists — shipped in feature 004
(`apps/api/src/agenith/projects/api/router.py`'s `update_project`, backed by
`projects/application/update_project.py`'s `UpdateProject`), `PROJECT_MANAGER`-gated exactly as
originally planned, with RBAC-negative-path tests already passing in
`apps/api/tests/projects/test_tenant_isolation.py`. The original research entry was written from
an incomplete read of `projects/api/router.py` during spec-writing (the grep used at the time
didn't surface the existing `PATCH` route). Caught and corrected during Phase 4 implementation,
before any duplicate endpoint was built — FR-008a is retracted; no backend work was needed for
project rename, only the Settings UI consuming the endpoint that was already there.

## Decision: Boards/Tasks/Files web screens are additive UI only — zero backend change

**Decision**: Build directly against the existing, tested endpoints:
- Boards: `GET /projects/{id}/boards`, `POST /projects/{id}/boards`, `GET /boards/{id}`,
  `GET /boards/{id}/tasks`, columns endpoints (spec 007).
- Tasks: task detail, move (`task:move` capability), comment (spec 007).
- Files: `POST /projects/{id}/files/upload-url`, `GET /projects/{id}/files`,
  `GET/DELETE /files/{id}` (spec 008).

**Rationale**: These contracts are already implemented, tested (56/57 and 41/42 tasks closed per
their own specs), and exercised by the mobile app (features 018-019) — reusing them as-is is the
entire reason this feature can ship the missing web screens without touching the API surface.

## Decision: Extend the existing token system rather than starting over

**Decision**: `apps/web/src/theme/tokens.css` (paper/ink/amber palette, Fraunces + Inter,
unified this session) is the single source of truth this feature builds on. FR-012's minimum
design system is documentation of the patterns already established (Topbar chip, sidebar active
state, card/table conventions) plus the handful this feature newly needs (table, modal, loading
state) — not a rewrite.

**Rationale**: The palette/type/layout decisions were made deliberately this session (avoiding
generic AI-design defaults, tied to the product's actual "AI proposes, human decides" premise) and
already passed a self-critique pass (accent-rule connection to the hero, topbar responsive fix).
Discarding it now would be waste without a concrete defect driving the discard — none was found.

**Alternatives considered**: Full visual reset — rejected, no defect in the existing system
justifies the cost; the actual defect is *coverage* (most screens never received it), not the
system itself.
