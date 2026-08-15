export interface ContextDto {
  id: string;
  content_snapshot: string;
  assembled_by: string;
  created_at: string;
  submitted_for_export: boolean;
}

export interface SuggestionDto {
  id?: string;
  suggested_content?: string;
  status: string;
}

export interface ExportRequestResultDto {
  id?: string;
  version_label?: string;
  approval_request_id: string | null;
  status?: string;
}

export interface ExportSummaryDto {
  id: string;
  version_label: string;
  created_at: string;
  approval_request_id: string | null;
}

export interface ExportDetailDto extends ExportSummaryDto {
  context_id: string;
  export_content: string;
}

async function handle<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const code = body?.detail?.error?.code ?? response.statusText;
    throw new Error(`SpecKit request failed: ${code}`);
  }
  return response.json();
}

export async function buildContext(projectId: string, ideaIds: string[], taskIds: string[]): Promise<ContextDto> {
  const response = await fetch(`/projects/${projectId}/speckit/contexts`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ idea_ids: ideaIds, task_ids: taskIds }),
  });
  return handle<ContextDto>(response);
}

export async function getContext(projectId: string, contextId: string): Promise<ContextDto> {
  const response = await fetch(`/projects/${projectId}/speckit/contexts/${contextId}`, { credentials: 'include' });
  return handle<ContextDto>(response);
}

export async function requestDraftAssistance(
  projectId: string,
  contextId: string,
  instruction: string,
): Promise<SuggestionDto> {
  const response = await fetch(`/projects/${projectId}/speckit/contexts/${contextId}/draft-assistance`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ instruction }),
  });
  return handle<SuggestionDto>(response);
}

export async function decideSuggestion(
  projectId: string,
  suggestionId: string,
  decision: 'accept' | 'decline',
): Promise<SuggestionDto> {
  const response = await fetch(`/projects/${projectId}/speckit/draft-suggestions/${suggestionId}/decide`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ decision }),
  });
  return handle<SuggestionDto>(response);
}

export async function requestExport(projectId: string, contextId: string): Promise<ExportRequestResultDto> {
  const response = await fetch(`/projects/${projectId}/speckit/contexts/${contextId}/export`, {
    method: 'POST',
    credentials: 'include',
  });
  return handle<ExportRequestResultDto>(response);
}

export async function listExports(projectId: string): Promise<ExportSummaryDto[]> {
  const response = await fetch(`/projects/${projectId}/speckit/exports`, { credentials: 'include' });
  return handle<ExportSummaryDto[]>(response);
}

export async function getExport(projectId: string, exportId: string): Promise<ExportDetailDto> {
  const response = await fetch(`/projects/${projectId}/speckit/exports/${exportId}`, { credentials: 'include' });
  return handle<ExportDetailDto>(response);
}
