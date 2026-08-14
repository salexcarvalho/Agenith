# API Contract: Mobile Project Work (Consumed Endpoints, None New)

This feature introduces zero new backend API endpoints (FR-017, SC-005). It documents which
existing contracts the mobile client consumes, extending 018's own consumed-endpoints list.

## From 006 (Ideas)

- List Ideas (Project-scoped)
- Get Idea detail
- Create Idea
- Update Idea
- List/add Idea comments
- Get Idea activity/lifecycle history

## From 007 (Boards & Tasks)

- List Board Tasks/columns
- Get Task detail (including checklist, comments, dependencies)
- Update Task content
- Move Task (atomic check-and-move endpoint, WIP-limit enforcement)
- Get Task/Board activity history

## From 012 (Agents, Skills & Runs)

- Start a run at GENERATE risk class for writing-assistance (via whichever endpoint 012 exposes for
  this — this feature does not introduce a mobile-specific variant)

## From 013 (Approval Engine)

- List pending `ApprovalRequest`s for the authenticated user
- Get request detail
- Submit decision (approve/reject with rationale)

## Non-enumeration and RBAC behavior

All of the above already implement server-side RBAC and non-enumerating denial (verified in
006/007/012/013's own specs this session) — the mobile client trusts and surfaces these exactly as
returned, never re-deriving permission client-side.
