/** Client for idea specification routes (feature 030, contracts/specification-api.md). */

export const SPECIFICATION_SECTION_KEYS = [
  'objective',
  'scope',
  'functional_requirements',
  'non_functional_requirements',
  'acceptance_criteria',
  'architecture_notes',
  'dependencies',
  'risks',
  'implementation_outline',
] as const;

export type SpecificationSectionKey = (typeof SPECIFICATION_SECTION_KEYS)[number];

export interface SpecificationDto {
  id: string;
  idea_id: string;
  version: number;
  status: 'generating' | 'draft' | 'current' | 'superseded' | 'discarded' | 'failed';
  sections: Record<string, string>;
  source_run_id: string | null;
  approval_request_id: string | null;
  created_by: string;
  approved_by: string | null;
  created_at: string;
  updated_at: string;
  approved_at: string | null;
}

export interface BlockedApprovalDto {
  approval_request_id: string;
}

export class SpecificationRequestError extends Error {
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
      // non-JSON body
    }
    throw new SpecificationRequestError(code);
  }
  return response.json();
}

export async function draftSpecification(projectId: string, ideaId: string): Promise<SpecificationDto> {
  const response = await fetch(`/projects/${projectId}/ideas/${ideaId}/specifications`, {
    method: 'POST',
    credentials: 'include',
  });
  return handle<SpecificationDto>(response);
}

export async function listSpecifications(projectId: string, ideaId: string): Promise<SpecificationDto[]> {
  const response = await fetch(`/projects/${projectId}/ideas/${ideaId}/specifications`, {
    credentials: 'include',
  });
  return handle<SpecificationDto[]>(response);
}

export async function editSpecificationSection(
  projectId: string,
  ideaId: string,
  specId: string,
  sectionKey: SpecificationSectionKey,
  content: string,
): Promise<SpecificationDto> {
  const response = await fetch(
    `/projects/${projectId}/ideas/${ideaId}/specifications/${specId}/sections/${sectionKey}`,
    {
      method: 'PATCH',
      credentials: 'include',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ content }),
    },
  );
  return handle<SpecificationDto>(response);
}

export async function approveSpecification(
  projectId: string,
  ideaId: string,
  specId: string,
): Promise<SpecificationDto | BlockedApprovalDto> {
  const response = await fetch(
    `/projects/${projectId}/ideas/${ideaId}/specifications/${specId}/approve`,
    { method: 'POST', credentials: 'include' },
  );
  if (response.status === 202) {
    return (await response.json()) as BlockedApprovalDto;
  }
  return handle<SpecificationDto>(response);
}

export function isBlockedApproval(
  result: SpecificationDto | BlockedApprovalDto,
): result is BlockedApprovalDto {
  return 'approval_request_id' in result && !('sections' in result);
}

export async function discardSpecification(
  projectId: string,
  ideaId: string,
  specId: string,
): Promise<SpecificationDto> {
  const response = await fetch(
    `/projects/${projectId}/ideas/${ideaId}/specifications/${specId}/discard`,
    { method: 'POST', credentials: 'include' },
  );
  return handle<SpecificationDto>(response);
}
