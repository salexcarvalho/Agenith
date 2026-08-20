export interface ProfileDto {
  id: string;
  email: string;
  display_name: string | null;
  avatar_url: string | null;
}

async function handle<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const code = body?.detail?.error?.code ?? response.statusText;
    throw new Error(code);
  }
  return response.json();
}

export async function fetchProfile(signal?: AbortSignal): Promise<ProfileDto> {
  return handle<ProfileDto>(await fetch('/users/me', { credentials: 'include', signal }));
}

export async function updateDisplayName(displayName: string | null): Promise<ProfileDto> {
  return handle<ProfileDto>(
    await fetch('/users/me', {
      method: 'PUT',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ display_name: displayName }),
    }),
  );
}

export async function uploadAvatar(file: File): Promise<ProfileDto> {
  const { upload_url, avatar_object_key } = await handle<{ upload_url: string; avatar_object_key: string }>(
    await fetch('/users/me/avatar/upload-url', {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content_type: file.type, size_bytes: file.size }),
    }),
  );

  await fetch(upload_url, { method: 'PUT', body: file });

  return handle<ProfileDto>(
    await fetch('/users/me/avatar/confirm', {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ avatar_object_key, content_type: file.type }),
    }),
  );
}

export async function removeAvatar(): Promise<void> {
  const response = await fetch('/users/me/avatar', { method: 'DELETE', credentials: 'include' });
  if (!response.ok) {
    throw new Error('Remove avatar failed');
  }
}

export async function renameProject(projectId: string, name: string): Promise<void> {
  await handle(
    await fetch(`/projects/${projectId}`, {
      method: 'PATCH',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name }),
    }),
  );
}

export async function archiveProject(projectId: string): Promise<void> {
  await handle(
    await fetch(`/projects/${projectId}/archive`, { method: 'POST', credentials: 'include' }),
  );
}

export async function renameWorkspace(workspaceId: string, name: string): Promise<void> {
  await handle(
    await fetch(`/workspaces/${workspaceId}`, {
      method: 'PATCH',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name }),
    }),
  );
}

export async function archiveWorkspace(workspaceId: string): Promise<void> {
  await handle(
    await fetch(`/workspaces/${workspaceId}/archive`, { method: 'POST', credentials: 'include' }),
  );
}

/** `role` is the caller's own membership role, returned by `GET /organizations`. Absent on the
 *  create response, which reports the new organization only. */
export interface OrganizationDto { id: string; name: string; role?: string }
export interface WorkspaceDto { id: string; organization_id: string; name: string; is_default: boolean; archived_at: string | null }
export interface ProjectDto { id: string; workspace_id: string; name: string; visibility: string; is_member?: boolean; archived_at?: string | null }

export async function listOrganizations(): Promise<OrganizationDto[]> {
  return handle<OrganizationDto[]>(await fetch('/organizations', { credentials: 'include' }));
}
export async function createOrganization(name: string): Promise<OrganizationDto> {
  return handle<OrganizationDto>(await fetch('/organizations', { method: 'POST', credentials: 'include', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name }) }));
}
export async function listWorkspaces(organizationId: string): Promise<WorkspaceDto[]> {
  return handle<WorkspaceDto[]>(await fetch(`/workspaces?organization_id=${encodeURIComponent(organizationId)}`, { credentials: 'include' }));
}
export async function createWorkspace(organizationId: string, name: string): Promise<WorkspaceDto> {
  return handle<WorkspaceDto>(await fetch('/workspaces', { method: 'POST', credentials: 'include', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ organization_id: organizationId, name }) }));
}
export async function listWorkspaceProjects(workspaceId: string, includeArchived = false): Promise<ProjectDto[]> {
  const query = includeArchived ? '?include_archived=true' : '';
  return handle<ProjectDto[]>(await fetch(`/projects/workspaces/${workspaceId}/projects${query}`, { credentials: 'include' }));
}
export async function createProject(workspaceId: string, name: string, visibility: 'PRIVATE' | 'WORKSPACE'): Promise<ProjectDto> {
  return handle<ProjectDto>(await fetch('/projects', { method: 'POST', credentials: 'include', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ workspace_id: workspaceId, name, visibility }) }));
}
export async function restoreProject(projectId: string): Promise<ProjectDto> {
  return handle<ProjectDto>(await fetch(`/projects/${projectId}/unarchive`, { method: 'POST', credentials: 'include' }));
}
