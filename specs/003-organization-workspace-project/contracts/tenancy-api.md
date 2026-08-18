# Contract: Organization, Workspace & Project Endpoints

All endpoints require a valid, non-expired, non-revoked session (per 002's authentication
contract) — enforced via `get_current_session`. Additionally, every endpoint below layers a
`memberships`-module authorization dependency on top; unauthorized requests get **404**, never a
distinguishable 403, per FR-016/research.md's non-enumeration decision (exception: the Workspace
archive-block response below intentionally uses 409, since it discloses no additional information
about entities the caller isn't already authorized to see).

Error responses use the standardized shape from `docs/architecture/SECURITY.md`:
`{"error": {"code": "...", "message": "..."}}`.

## `POST /organizations`

**Request**: `{"name": string}`

**Response 201**: `{"id": string, "name": string, "default_workspace_id": string}` (FR-001,
FR-002) — creates the Organization, an `OrganizationMembership` row with role `OWNER` for the
caller, and a default Workspace, all in one transaction.

**Response 422**: name empty or exceeds max length (FR-001 acceptance scenario 3).

## `GET /organizations`

**Response 200**: `[{"id": string, "name": string, "role": "OWNER" | "ADMIN" | "MEMBER"}]` — lists
only Organizations the caller has a membership row in (FR-011), each carrying the caller's own
membership role so a client can gate owner-only UI without a follow-up request per organization.
A bare array, matching every other listing endpoint in this contract.

## `POST /workspaces`

**Request**: `{"organization_id": string, "name": string}`

**Response 201**: `{"id": string, "organization_id": string, "name": string}` (FR-003)

**Response 404**: caller has no `OrganizationMembership` for `organization_id` (FR-016).

## `PATCH /workspaces/{id}`

**Request**: `{"name": string}` (rename only in this feature's scope)

**Response 200**: updated Workspace. (FR-004)

**Response 404**: caller lacks access, or Workspace does not exist.

## `POST /workspaces/{id}/archive`

**Response 200**: `{"status": "archived"}` (FR-005)

**Response 409**: `{"error": {"code": "workspace_has_active_projects", "active_project_count":
number}}` — Workspace still has ≥1 non-archived Project (FR-006, research.md).

**Response 404**: caller lacks access, or Workspace does not exist.

## `GET /workspaces?organization_id={id}`

**Response 200**: `{"workspaces": [{"id": string, "name": string, "is_default": boolean,
"archived_at": string | null}]}` — active workspaces by default; an `include_archived=true` query
flag includes archived ones. Requires `OrganizationMembership` for `organization_id`.

## `POST /projects`

**Request**: `{"workspace_id": string, "name": string, "visibility": "PRIVATE" | "WORKSPACE"}`

**Response 201**: `{"id": string, "workspace_id": string, "name": string, "visibility": string}`
(FR-007) — creates the Project and a `ProjectMembership` row for the caller in the same
transaction (data-model.md's Creation rule).

**Response 404**: caller lacks `OrganizationMembership` for the Workspace's parent Organization.

**Response 422**: invalid `visibility` value.

## `GET /projects/{id}`

**Response 200**: `{"id": string, "workspace_id": string, "name": string, "visibility": string,
"is_member": true, "archived_at": string | null}` — the single Project read. Requires explicit
`ProjectMembership`; workspace visibility alone is not enough.

**Response 404**: `{"error": {"code": "project_not_found"}}` — identical whether the Project does
not exist, belongs to another tenant, or is `WORKSPACE`-visible to the caller in a listing but
not membership-granted (FR-012 listing-only, FR-016 non-enumeration).

**Response 401**: no session.

Declared after `/projects/switcher` and `/projects/home` in the router so those literal paths are
not captured as a `{project_id}` value.

## `PATCH /projects/{id}`

**Request**: `{"name"?: string, "visibility"?: "PRIVATE" | "WORKSPACE"}`

**Response 200**: updated Project. (FR-009)

**Response 404**: caller lacks `ProjectMembership`, or Project does not exist/is not visible to
caller.

## `POST /projects/{id}/archive`

**Response 200**: `{"status": "archived"}` (FR-010)

**Response 404**: caller lacks `ProjectMembership`, or Project does not exist.

## `GET /projects/switcher`

**Response 200**: `{"projects": [{"id": string, "name": string, "workspace_id": string,
"workspace_name": string, "organization_id": string, "organization_name": string}]}` — every
Project the caller has explicit `ProjectMembership` in, grouped by Workspace/Organization
(FR-013). Does **not** include WORKSPACE-visibility Projects the caller can only see in a listing
but is not a member of — the switcher is membership-scoped, not listing-scoped (listing-only
discoverability is a separate, lower-privilege view; see `GET /projects/workspaces/{id}/projects` below).

## `GET /projects/workspaces/{id}/projects`

**Response 200**: `{"projects": [{"id": string, "name": string, "visibility": string,
"is_member": boolean}]}` — every Project in the Workspace visible to the caller: all
`PRIVATE`-visibility Projects the caller is an explicit member of, plus all `WORKSPACE`-visibility
Projects regardless of membership (listing-only — `is_member: false` for ones the caller can see
listed but not open). Requires `OrganizationMembership` for the Workspace's parent Organization.

## `GET /projects/home`

**Response 200**: `{"projects": [...same shape as /projects/switcher...], "has_zero_projects":
boolean}` (FR-014, FR-015) — aggregates the caller's accessible Projects and assigned work
(assigned-work fields are `null`/empty in this feature since no work-item feature exists yet;
`006`+ populate them). `has_zero_projects: true` signals the Web client to render the guided empty
state rather than an error (FR-015).
