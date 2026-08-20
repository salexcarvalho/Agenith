export interface ConnectionDto {
  id: string;
  masked_display: string;
  github_account_login: string;
  connected_by: string;
  created_at: string;
}

export interface RepositoryLinkDto {
  id: string;
  repository_owner: string;
  repository_name: string;
  linked_by: string;
  created_at: string;
}

export interface DraftDto {
  task_id?: string;
  title?: string;
  body?: string;
  status: string;
}

export interface IssueCreateResultDto {
  external_id?: string;
  external_url?: string;
  status: string;
  approval_request_id?: string;
}

export interface IssueStatusDto {
  external_id: string | null;
  external_url: string | null;
  status: string | null;
  repository_link_id: string | null;
}

async function handle<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const code = body?.detail?.error?.code ?? response.statusText;
    throw new Error(`GitHub integration request failed: ${code}`);
  }
  return response.json();
}

export async function connectAccount(orgId: string, accessToken: string): Promise<ConnectionDto> {
  const response = await fetch(`/organizations/${orgId}/integrations/github/connection`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ access_token: accessToken }),
  });
  return handle<ConnectionDto>(response);
}

export async function getConnection(orgId: string): Promise<ConnectionDto | null> {
  const response = await fetch(`/organizations/${orgId}/integrations/github/connection`, { credentials: 'include' });
  if (response.status === 404) return null;
  return handle<ConnectionDto>(response);
}

export async function revokeConnection(orgId: string): Promise<void> {
  const response = await fetch(`/organizations/${orgId}/integrations/github/connection`, {
    method: 'DELETE',
    credentials: 'include',
  });
  return handle<void>(response);
}

export async function linkRepository(
  projectId: string,
  repositoryOwner: string,
  repositoryName: string,
): Promise<RepositoryLinkDto> {
  const response = await fetch(`/projects/${projectId}/integrations/github/repositories`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ repository_owner: repositoryOwner, repository_name: repositoryName }),
  });
  return handle<RepositoryLinkDto>(response);
}

export async function listRepositoryLinks(projectId: string): Promise<RepositoryLinkDto[]> {
  const response = await fetch(`/projects/${projectId}/integrations/github/repositories`, { credentials: 'include' });
  return handle<RepositoryLinkDto[]>(response);
}

export async function requestDraft(taskId: string, instruction: string): Promise<DraftDto> {
  const response = await fetch(`/tasks/${taskId}/integrations/github/draft`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ instruction }),
  });
  return handle<DraftDto>(response);
}

export async function submitManualDraft(taskId: string, title: string, body: string): Promise<DraftDto> {
  const response = await fetch(`/tasks/${taskId}/integrations/github/draft`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title, body }),
  });
  return handle<DraftDto>(response);
}

export async function createIssue(taskId: string, title: string, body: string): Promise<IssueCreateResultDto> {
  const response = await fetch(`/tasks/${taskId}/integrations/github/issue`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title, body }),
  });
  return handle<IssueCreateResultDto>(response);
}

export async function getIssueStatus(taskId: string): Promise<IssueStatusDto | null> {
  const response = await fetch(`/tasks/${taskId}/integrations/github/issue`, { credentials: 'include' });
  if (response.status === 404) return null;
  return handle<IssueStatusDto>(response);
}

export interface MirrorItemDto {
  kind: 'pr' | 'commit' | 'check';
  identifier: string;
  url: string | null;
  state: string | null;
}

export interface MirrorRefDto {
  external_id: string;
  external_url: string | null;
  issue_state: string | null;
  issue_state_updated_at: string | null;
  diverged: boolean;
  items: MirrorItemDto[];
}

/** Feature 033: mirrored GitHub state (issue/PR/commit/check) for a linked task. */
export async function fetchMirror(taskId: string): Promise<MirrorRefDto[] | null> {
  const response = await fetch(`/tasks/${taskId}/integrations/github/mirror`, { credentials: 'include' });
  if (response.status === 404) return null;
  const body = await handle<{ refs: MirrorRefDto[] }>(response);
  return body.refs;
}

export interface SyncSettingsDto {
  auto_move_on_issue_close: boolean;
  target_column_id: string | null;
}

/** Feature 033: per-project inbound sync settings (auto-move on issue close, default off). */
export async function fetchSyncSettings(projectId: string): Promise<SyncSettingsDto> {
  const response = await fetch(`/projects/${projectId}/github/sync-settings`, { credentials: 'include' });
  return handle<SyncSettingsDto>(response);
}

export async function updateSyncSettings(projectId: string, settings: SyncSettingsDto): Promise<SyncSettingsDto> {
  const response = await fetch(`/projects/${projectId}/github/sync-settings`, {
    method: 'PUT',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(settings),
  });
  return handle<SyncSettingsDto>(response);
}

export interface IssueBatchOutcomeDto {
  task_id: string;
  status: 'created' | 'failed';
  issue_url: string | null;
  error: string | null;
}

export interface IssueBatchResultDto {
  status: 'completed' | 'pending_approval';
  approval_request_id?: string;
  outcomes: IssueBatchOutcomeDto[];
}

/** Feature 032: submits one batch of Tasks as GitHub issues behind a single approval check. */
export async function createIssueBatch(projectId: string, taskIds: string[]): Promise<IssueBatchResultDto> {
  const response = await fetch(`/projects/${projectId}/github/issue-batches`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ task_ids: taskIds }),
  });
  if (response.status === 202) {
    const body = await response.json();
    return { status: 'pending_approval', approval_request_id: body.approval_request_id, outcomes: [] };
  }
  const body = await handle<{ outcomes: IssueBatchOutcomeDto[] }>(response);
  return { status: 'completed', outcomes: body.outcomes };
}
