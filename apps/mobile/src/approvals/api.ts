import { apiFetch } from '../api/client';

export interface ApprovalRequestSummary {
  id: string;
  risk_class: string;
  status: string;
  initiating_actor_id: string;
  created_at: string;
}

export interface ApprovalDecision {
  approver_id: string;
  decision: string;
  rationale: string;
  created_at: string;
}

export interface ApprovalRequestDetail {
  id: string;
  risk_class: string;
  action_context: Record<string, unknown>;
  initiating_actor_id: string;
  status: string;
  decisions: ApprovalDecision[];
}

export async function listPendingApprovals(projectId: string): Promise<ApprovalRequestSummary[]> {
  const all = await apiFetch<ApprovalRequestSummary[]>(`/projects/${projectId}/approvals/requests`);
  return all.filter((r) => r.status === 'pending');
}

export function listAllApprovals(projectId: string): Promise<ApprovalRequestSummary[]> {
  return apiFetch(`/projects/${projectId}/approvals/requests`);
}

export function getApprovalRequest(projectId: string, requestId: string): Promise<ApprovalRequestDetail> {
  return apiFetch(`/projects/${projectId}/approvals/requests/${requestId}`);
}

export function decideApprovalRequest(
  projectId: string,
  requestId: string,
  decision: 'approve' | 'reject',
  rationale: string,
): Promise<ApprovalDecision> {
  return apiFetch(`/projects/${projectId}/approvals/requests/${requestId}/decisions`, {
    method: 'POST',
    body: { decision, rationale },
  });
}
