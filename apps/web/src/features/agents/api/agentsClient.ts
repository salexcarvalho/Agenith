export interface SkillDto {
  id: string;
  name: string;
  risk_class: string;
}

export interface AgentDto {
  id: string;
  name: string;
  version: string;
  skills: SkillDto[];
}

export interface EnablementDto {
  agent_id: string;
  enabled: boolean;
  enabled_by: string;
  updated_at: string;
}

export interface RunSummaryDto {
  id: string;
  status: string;
  agent_id: string;
  skill_id: string | null;
  requested_by: string;
  created_at: string;
}

export interface StepDto {
  id: string;
  sequence: number;
  kind: string;
  description: string;
  status: string;
  usage_record_id: string | null;
}

export interface ArtifactDto {
  id: string;
  step_id: string;
  kind: string;
  content: string;
}

export interface RunTimelineDto extends RunSummaryDto {
  model_provider: string | null;
  model_id: string | null;
  request_content: string;
  context_summary: string | null;
  final_outcome_summary: string | null;
  steps: StepDto[];
  artifacts: ArtifactDto[];
}

async function handle<T>(response: Response): Promise<T> {
  if (!response.ok) {
    throw new Error(`Agents request failed: ${response.statusText}`);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return response.json();
}

export async function fetchCatalog(): Promise<AgentDto[]> {
  const response = await fetch('/agents/catalog', { credentials: 'include' });
  return handle<AgentDto[]>(response);
}

export async function listEnablements(projectId: string): Promise<EnablementDto[]> {
  const response = await fetch(`/projects/${projectId}/agents/enablements`, { credentials: 'include' });
  return handle<EnablementDto[]>(response);
}

export async function setEnablement(
  projectId: string,
  agentId: string,
  enabled: boolean,
): Promise<EnablementDto> {
  const response = await fetch(`/projects/${projectId}/agents/enablements/${agentId}`, {
    method: 'PATCH',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ enabled }),
  });
  return handle<EnablementDto>(response);
}

export async function startRun(
  projectId: string,
  args: { agentId: string; skillId?: string | null; requestContent: string },
): Promise<RunSummaryDto> {
  const response = await fetch(`/projects/${projectId}/agents/runs`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      agent_id: args.agentId,
      skill_id: args.skillId ?? null,
      request_content: args.requestContent,
    }),
  });
  return handle<RunSummaryDto>(response);
}

export async function listRuns(projectId: string): Promise<RunSummaryDto[]> {
  const response = await fetch(`/projects/${projectId}/agents/runs`, { credentials: 'include' });
  return handle<RunSummaryDto[]>(response);
}

export async function fetchRunTimeline(projectId: string, runId: string): Promise<RunTimelineDto> {
  const response = await fetch(`/projects/${projectId}/agents/runs/${runId}`, { credentials: 'include' });
  return handle<RunTimelineDto>(response);
}

export interface MemoryRecordDto {
  id: string;
  content: string;
  source_run_id: string | null;
  source_agent_id: string | null;
  created_at: string;
}

export interface GrantDto {
  id: string;
  source_project_id: string;
  target_project_id: string;
  granted_by: string;
  reason: string;
  created_at: string;
  revoked_at: string | null;
}

export interface RetentionPolicyDto {
  project_id: string;
  window_days: number | null;
}

export async function fetchProjectMemory(projectId: string): Promise<MemoryRecordDto[]> {
  const response = await fetch(`/projects/${projectId}/memory`, { credentials: 'include' });
  return handle<MemoryRecordDto[]>(response);
}

export async function deleteMemoryRecord(projectId: string, recordId: string): Promise<void> {
  const response = await fetch(`/projects/${projectId}/memory/${recordId}`, {
    method: 'DELETE',
    credentials: 'include',
  });
  return handle<void>(response);
}

export async function fetchMemoryFrom(projectId: string, sourceProjectId: string): Promise<MemoryRecordDto[]> {
  const response = await fetch(`/projects/${projectId}/memory/from/${sourceProjectId}`, {
    credentials: 'include',
  });
  return handle<MemoryRecordDto[]>(response);
}

export async function listGrants(projectId: string): Promise<GrantDto[]> {
  const response = await fetch(`/projects/${projectId}/memory/grants`, { credentials: 'include' });
  return handle<GrantDto[]>(response);
}

export async function createGrant(
  sourceProjectId: string,
  targetProjectId: string,
  reason: string,
): Promise<GrantDto> {
  const response = await fetch('/memory/grants', {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ source_project_id: sourceProjectId, target_project_id: targetProjectId, reason }),
  });
  return handle<GrantDto>(response);
}

export async function revokeGrant(grantId: string): Promise<void> {
  const response = await fetch(`/memory/grants/${grantId}`, { method: 'DELETE', credentials: 'include' });
  return handle<void>(response);
}

export async function setRetentionPolicy(
  projectId: string,
  windowDays: number | null,
): Promise<RetentionPolicyDto> {
  const response = await fetch(`/projects/${projectId}/memory/retention-policy`, {
    method: 'PUT',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ window_days: windowDays }),
  });
  return handle<RetentionPolicyDto>(response);
}
