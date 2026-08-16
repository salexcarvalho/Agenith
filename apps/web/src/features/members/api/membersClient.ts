export interface MemberDto {
  user_id: string;
  email: string;
  role: string;
  approver: boolean;
}

export interface OrganizationMemberDto {
  user_id: string;
  email: string;
  role: string;
  lifecycle_state: 'active' | 'inactive' | 'deleted';
  lifecycle_changed_at: string | null;
}
export interface WorkspaceMemberDto { user_id: string; email: string; role: string; }
export interface InvitationDto { id: string; invitee_user_id: string; suggested_role: string; state: string; proposed_at: string; expires_at: string; }
export interface MyInvitationDto { id: string; project_id: string; project_name: string; suggested_role: string; proposed_at: string; expires_at: string; }
export interface AuthorizationAuditEventDto { id: string; event_type: string; actor_user_id: string; subject_user_id: string | null; organization_id: string | null; workspace_id: string | null; project_id: string | null; created_at: string; }

export class MembersApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly organizationIds?: string[],
  ) {
    super(message);
  }
}

async function handle<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const errorDetail = body?.detail?.error ?? body?.error;
    const code = errorDetail?.code ?? response.statusText;
    throw new MembersApiError(String(code), response.status, errorDetail?.organization_ids);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return response.json();
}

export async function updateProjectMember(
  projectId: string,
  userId: string,
  changes: { role: string; approver: boolean },
): Promise<MemberDto> {
  const response = await fetch(`/projects/${projectId}/members/${userId}`, {
    method: 'PATCH', credentials: 'include', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(changes),
  });
  const updated = await handle<{ user_id: string; role: string; approver: boolean }>(response);
  return { ...updated, email: '' };
}

export async function revokeProjectMember(projectId: string, userId: string): Promise<void> {
  const response = await fetch(`/projects/${projectId}/members/${userId}/revoke`, {
    method: 'POST', credentials: 'include',
  });
  await handle<{ status: string }>(response);
}

export async function fetchOrganizationMembers(organizationId: string): Promise<OrganizationMemberDto[]> {
  const response = await fetch(`/organizations/${organizationId}/members`, { credentials: 'include' });
  return (await handle<{ members: OrganizationMemberDto[] }>(response)).members;
}

export async function fetchWorkspaceMembers(workspaceId: string): Promise<WorkspaceMemberDto[]> {
  const response = await fetch(`/workspaces/${workspaceId}/members`, { credentials: 'include' });
  const body = await handle<{ members?: WorkspaceMemberDto[] }>(response);
  return body.members ?? [];
}

export async function updateWorkspaceMember(
  workspaceId: string, userId: string, role: string,
): Promise<void> {
  const response = await fetch(`/workspaces/${workspaceId}/members/${userId}`, {
    method: 'PATCH', credentials: 'include', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ role }),
  });
  await handle(response);
}

export async function updateOrganizationMember(
  organizationId: string, userId: string, role: string,
): Promise<void> {
  const response = await fetch(`/organizations/${organizationId}/members/${userId}`, {
    method: 'PATCH', credentials: 'include', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ role }),
  });
  await handle(response);
}

export async function fetchProjectMembers(projectId: string): Promise<MemberDto[]> {
  const response = await fetch(`/projects/${projectId}/members`, { credentials: 'include' });
  const body = await handle<{ members: MemberDto[] }>(response);
  return body.members;
}

export async function fetchProjectInvitations(projectId: string): Promise<InvitationDto[]> {
  const response = await fetch(`/projects/${projectId}/invitations`, { credentials: 'include' });
  return (await handle<{ invitations: InvitationDto[] }>(response)).invitations;
}

export async function proposeProjectInvitation(projectId: string, inviteeUserId: string, suggestedRole: string): Promise<void> {
  await handle(await fetch(`/projects/${projectId}/invitations`, {
    method: 'POST', credentials: 'include', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ invitee_user_id: inviteeUserId, suggested_role: suggestedRole }),
  }));
}

export async function lookupInviteeByEmail(projectId: string, email: string): Promise<{ user_id: string; email: string }> {
  return handle(await fetch(`/projects/${projectId}/invitations/lookup?email=${encodeURIComponent(email)}`, {
    credentials: 'include',
  }));
}

export async function fetchMyInvitations(): Promise<MyInvitationDto[]> {
  const body = await handle<{ invitations?: MyInvitationDto[] }>(
    await fetch('/invitations/mine', { credentials: 'include' }),
  );
  return body.invitations ?? [];
}

export async function acceptInvitation(invitationId: string): Promise<void> {
  await handle(await fetch(`/invitations/${invitationId}/accept`, { method: 'POST', credentials: 'include' }));
}

export async function decideProjectInvitation(projectId: string, invitationId: string, action: 'approve' | 'reject' | 'cancel'): Promise<void> {
  await handle(await fetch(`/projects/${projectId}/invitations/${invitationId}/${action}`, { method: 'POST', credentials: 'include' }));
}

export async function fetchAuthorizationAuditEvents(organizationId: string): Promise<AuthorizationAuditEventDto[]> {
  const response = await fetch(`/authorization-audit-events?organization_id=${encodeURIComponent(organizationId)}`, { credentials: 'include' });
  return (await handle<{ events: AuthorizationAuditEventDto[] }>(response)).events;
}

export async function administrativeDeactivate(organizationId: string, userId: string): Promise<void> {
  await handle(
    await fetch(`/organizations/${organizationId}/members/${userId}/deactivate`, {
      method: 'POST',
      credentials: 'include',
    }),
  );
}

export async function administrativeReactivate(organizationId: string, userId: string): Promise<void> {
  await handle(
    await fetch(`/organizations/${organizationId}/members/${userId}/reactivate`, {
      method: 'POST',
      credentials: 'include',
    }),
  );
}

export async function transferOwnership(organizationId: string, toUserId: string): Promise<void> {
  await handle(
    await fetch(`/organizations/${organizationId}/ownership-transfer`, {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ to_user_id: toUserId }),
    }),
  );
}
