# Contract: RBAC, Membership & Invitations Endpoints

All endpoints require a valid, non-expired, non-revoked session (`get_current_session`, reused
from 002/003). Every endpoint layers a capability check from `memberships/domain/capability_matrix.py`
on top; unauthorized requests get **404** for resource-existence-adjacent denials (consistent with
003's FR-016 non-enumeration discipline, carried forward as FR-019) or **403** specifically for
"you can act on this resource but lack the specific capability" cases where the resource's
existence is already known to the caller (e.g., a Project member without invite capability
attempting to propose an invitation — they already know the Project exists, so 403 discloses
nothing new).

Error responses use the standardized shape: `{"error": {"code": "...", "message": "..."}}`.

## `PATCH /organizations/{id}/members/{user_id}`

**Request**: `{"role": "OWNER" | "ADMIN" | "MEMBER"}`

**Response 200**: updated membership. (FR-002)

**Response 403**: caller lacks role-assignment capability (not OWNER/ADMIN).

**Response 409**: `{"error": {"code": "last_owner_required", "message": "..."}}` — the change
would leave the Organization with zero OWNERs (FR-003).

**Response 404**: caller lacks `OrganizationMembership`, or Organization/target user does not
exist/is not a member.

## `PATCH /workspaces/{id}/members/{user_id}`

**Request**: `{"role": "OWNER" | "ADMIN" | "MEMBER" | "VIEWER"}`

**Response 200**: updated (or newly created, if none existed) WorkspaceMembership. (FR-002)

**Response 403**: caller lacks Workspace role-assignment capability.

**Response 404**: caller lacks access to the Workspace, or it does not exist.

## `PATCH /projects/{id}/members/{user_id}`

**Request**: `{"role"?: "PROJECT_MANAGER" | "EDITOR" | "MEMBER" | "VIEWER", "approver"?: boolean}`

**Response 200**: updated ProjectMembership.

**Response 403**: caller lacks Project role-assignment capability (not PROJECT_MANAGER).

**Response 404**: caller lacks `ProjectMembership`, or Project/target user does not exist/is not a
member.

## `POST /projects/{id}/invitations`

**Request**: `{"invitee_user_id": string, "suggested_role": "PROJECT_MANAGER" | "EDITOR" |
"MEMBER" | "VIEWER"}`

**Response 201**: `{"id": string, "project_id": string, "invitee_user_id": string,
"suggested_role": string, "state": "pending", "expires_at": string}` (FR-005)

**Response 403**: caller's Project role lacks invite capability (e.g., VIEWER).

**Response 404**: caller lacks `ProjectMembership`, or Project does not exist.

**Response 409**: `{"error": {"code": "already_member", ...}}` if invitee is already a Project
member, or `{"error": {"code": "invitation_already_pending", ...}}` if a pending invitation for
this user/Project pair already exists (FR-006).

## `POST /projects/{id}/invitations/{invitation_id}/approve`

**Response 200**: `{"id": string, "state": "approved", "decided_at": string}` (FR-008, FR-010)

**Response 403**: caller is not a PROJECT_MANAGER of the Project.

**Response 409**: `{"error": {"code": "invitation_not_pending", ...}}` if the invitation is not in
`pending` state, or `{"error": {"code": "invitation_expired", ...}}` if past `expires_at`.

## `POST /projects/{id}/invitations/{invitation_id}/reject`

**Response 200**: `{"id": string, "state": "rejected", "decided_at": string}` (FR-008, FR-009)

**Response 403**: caller is not a PROJECT_MANAGER of the Project.

**Response 409**: same as approve — must be `pending` and non-expired.

## `POST /projects/{id}/invitations/{invitation_id}/cancel`

**Response 200**: `{"id": string, "state": "canceled"}` (FR-015)

**Response 403**: caller is neither the original inviter nor a PROJECT_MANAGER of the Project.

**Response 409**: `{"error": {"code": "invitation_not_cancelable", ...}}` if already in a terminal
state (`accepted`/`rejected`/`expired`/already `canceled`).

## `POST /invitations/{invitation_id}/accept`

Caller must be the invitation's `invitee_user_id` (enforced — not a path param, taken from the
authenticated session, so no one can accept on another user's behalf).

**Response 200**: `{"project_id": string, "role": string, "organization_membership_created":
boolean, "workspace_membership_created": boolean}` (FR-011) — atomically creates the
`OrganizationMembership` (role MEMBER) and `WorkspaceMembership` (role VIEWER) the invitee lacked,
plus the `ProjectMembership` with the approved role, in one transaction.

**Response 403**: caller is not the invitation's invitee.

**Response 409**: `{"error": {"code": "invitation_not_approved", ...}}` if not in `approved`
state, or `{"error": {"code": "invitation_expired", ...}}` if past `expires_at` (FR-012, FR-014).

Acceptance provisions the whole membership path (FR-013): the response reports
`organization_membership_created` and `workspace_membership_created` so a client can tell a first
-time join from a pre-existing one. Roles the invitee already holds are never downgraded.

## `POST /projects/{id}/members/{user_id}/revoke`

**Response 200**: `{"status": "revoked"}` (FR-016)

**Response 403**: caller is not a PROJECT_MANAGER of the Project.

**Response 404**: target user is not currently a Project member, or Project does not exist/caller
lacks access.

## `GET /projects/{id}/invitations`

**Response 200**: `{"invitations": [{"id": string, "invitee_user_id": string, "suggested_role":
string, "state": string, "proposed_at": string, "expires_at": string}]}` — lists all invitations
(any state) for the Project. Requires `ProjectMembership`.

## `GET /authorization-audit-events`

Optional `organization_id` query parameter narrows the listing to one Organization (404 if the
caller has no membership in it). Omitted, the listing spans every Organization the caller belongs
to. Every event carries its full Organization/Workspace/Project path, resolved at write time.

**Response 200**: `{"events": [{"id": string, "event_type": string, "actor_user_id": string,
"subject_user_id": string | null, "organization_id": string | null, "workspace_id": string | null,
"project_id": string | null, "created_at": string}]}` (FR-017) — scoped to events the caller has
tenancy access to see (filtered server-side by the caller's Organization/Workspace/Project
memberships, never client-filtered).
