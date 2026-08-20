/** Client for the board-analysis routes (feature 029, contracts/analysis-api.md). */

export interface AnalysisEntryDto {
  id: string;
  card_id: string;
  justification: string;
  resolution: 'pending' | 'accepted' | 'rejected' | 'skipped';
}

export interface AnalysisGroupDto {
  id: string;
  name: string;
  position: string;
  lane_id: string | null;
  entries: AnalysisEntryDto[];
}

export interface AnalysisDto {
  id: string;
  status: 'running' | 'proposed' | 'applied' | 'dismissed' | 'superseded' | 'failed';
  run_id: string;
  triggered_by: string;
  applied_by: string | null;
  approval_request_id: string | null;
  created_at: string;
  groups: AnalysisGroupDto[];
}

export interface ApplyResultDto {
  applied: string[];
  rejected: string[];
  skipped: string[];
  analysis: AnalysisDto;
}

/** 202: the apply is waiting on a human approval (013) — nothing was written. */
export interface BlockedApplyDto {
  approval_request_id: string;
}

/** Distinguishes product-level rejections (error codes the UI names) from transport failures. */
export class AnalysisRequestError extends Error {
  constructor(public code: string) {
    super(code);
  }
}

async function handle<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let code = 'generic';
    try {
      const body = await response.json();
      code = body?.detail?.error?.code ?? 'generic';
    } catch {
      // non-JSON error body — keep the generic code
    }
    throw new AnalysisRequestError(code);
  }
  return response.json();
}

export async function triggerAnalysis(projectId: string): Promise<AnalysisDto> {
  const response = await fetch(`/projects/${projectId}/brainstorm/analyses`, {
    method: 'POST',
    credentials: 'include',
  });
  return handle<AnalysisDto>(response);
}

export async function fetchCurrentAnalysis(projectId: string): Promise<AnalysisDto | null> {
  const response = await fetch(`/projects/${projectId}/brainstorm/analyses/current`, {
    credentials: 'include',
  });
  if (response.status === 404) return null;
  return handle<AnalysisDto>(response);
}

export async function renameAnalysisGroup(
  projectId: string,
  analysisId: string,
  groupId: string,
  name: string,
): Promise<AnalysisGroupDto> {
  const response = await fetch(
    `/projects/${projectId}/brainstorm/analyses/${analysisId}/groups/${groupId}`,
    {
      method: 'PATCH',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ name }),
    },
  );
  return handle<AnalysisGroupDto>(response);
}

export async function applyAnalysis(
  projectId: string,
  analysisId: string,
  entries: { entry_id: string; resolution: 'accepted' | 'rejected' }[] | null,
): Promise<ApplyResultDto | BlockedApplyDto> {
  const response = await fetch(
    `/projects/${projectId}/brainstorm/analyses/${analysisId}/apply`,
    {
      method: 'POST',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(entries === null ? {} : { entries }),
    },
  );
  if (response.status === 202) {
    return (await response.json()) as BlockedApplyDto;
  }
  return handle<ApplyResultDto>(response);
}

export function isBlockedApply(result: ApplyResultDto | BlockedApplyDto): result is BlockedApplyDto {
  return 'approval_request_id' in result;
}

export async function dismissAnalysis(projectId: string, analysisId: string): Promise<AnalysisDto> {
  const response = await fetch(
    `/projects/${projectId}/brainstorm/analyses/${analysisId}/dismiss`,
    { method: 'POST', credentials: 'include' },
  );
  return handle<AnalysisDto>(response);
}
