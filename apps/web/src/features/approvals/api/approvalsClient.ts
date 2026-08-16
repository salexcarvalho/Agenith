export interface PolicyDto {
  risk_class: string;
  autonomy_level: string;
  is_default: boolean;
}

export interface RequestSummaryDto {
  id: string;
  risk_class: string;
  status: string;
  initiating_actor_id: string;
  created_at: string;
}

export interface DecisionDto {
  approver_id: string;
  decision: string;
  rationale: string;
  created_at: string;
}

export interface RequestDetailDto extends RequestSummaryDto {
  action_context: Record<string, unknown>;
  decisions: DecisionDto[];
}

async function handle<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    const code = body?.detail?.error?.code ?? response.statusText;
    throw new Error(`Approvals request failed: ${code}`);
  }
  return response.json();
}

export async function getPolicy(scopeType: 'project' | 'workspace' | 'organization', scopeId: string): Promise<PolicyDto[]> {
  const response = await fetch(`/${scopeType}/${scopeId}/approvals/policy`, { credentials: 'include' });
  return handle<PolicyDto[]>(response);
}

export async function setPolicy(
  scopeType: 'project' | 'workspace' | 'organization',
  scopeId: string,
  riskClass: string,
  autonomyLevel: string,
): Promise<PolicyDto> {
  const response = await fetch(`/${scopeType}/${scopeId}/approvals/policy/${riskClass}`, {
    method: 'PUT',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ autonomy_level: autonomyLevel }),
  });
  return handle<PolicyDto>(response);
}

export async function listRequests(projectId: string): Promise<RequestSummaryDto[]> {
  const response = await fetch(`/projects/${projectId}/approvals/requests`, { credentials: 'include' });
  return handle<RequestSummaryDto[]>(response);
}

export async function getRequest(projectId: string, requestId: string): Promise<RequestDetailDto> {
  const response = await fetch(`/projects/${projectId}/approvals/requests/${requestId}`, { credentials: 'include' });
  return handle<RequestDetailDto>(response);
}

export async function cancelRequest(projectId: string, requestId: string): Promise<{ id: string; status: string }> {
  const response = await fetch(`/projects/${projectId}/approvals/requests/${requestId}/cancel`, {
    method: 'POST',
    credentials: 'include',
  });
  return handle<{ id: string; status: string }>(response);
}

export async function decideRequest(
  projectId: string,
  requestId: string,
  decision: 'approve' | 'reject',
  rationale: string,
): Promise<DecisionDto> {
  const response = await fetch(`/projects/${projectId}/approvals/requests/${requestId}/decisions`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ decision, rationale }),
  });
  return handle<DecisionDto>(response);
}
