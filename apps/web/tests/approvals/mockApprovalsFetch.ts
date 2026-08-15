import type { PolicyDto, RequestDetailDto, RequestSummaryDto } from '../../src/features/approvals/api/approvalsClient';

const RISK_CLASSES = ['READ', 'GENERATE', 'INTERNAL_WRITE', 'EXTERNAL_WRITE', 'DESTRUCTIVE', 'SECURITY_SENSITIVE'];
const DEFAULTS: Record<string, string> = {
  READ: 'AUTO',
  GENERATE: 'AUTO',
  INTERNAL_WRITE: 'HUMAN_REQUIRED',
  EXTERNAL_WRITE: 'HUMAN_REQUIRED',
  DESTRUCTIVE: 'HUMAN_REQUIRED',
  SECURITY_SENSITIVE: 'HUMAN_REQUIRED',
};

interface MockApprovalsState {
  policies: Record<string, string>;
  requests: RequestSummaryDto[];
  details: Record<string, RequestDetailDto>;
}

/** Mocks the approvals endpoints against an in-memory store. */
export function mockApprovalsFetch(): MockApprovalsState {
  const state: MockApprovalsState = { policies: {}, requests: [], details: {} };

  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';
    const body = init?.body ? JSON.parse(init.body as string) : undefined;

    if (url.match(/\/approvals\/policy$/) && method === 'GET') {
      const entries: PolicyDto[] = RISK_CLASSES.map((rc) => ({
        risk_class: rc,
        autonomy_level: state.policies[rc] ?? DEFAULTS[rc],
        is_default: state.policies[rc] === undefined,
      }));
      return new Response(JSON.stringify(entries), { status: 200 });
    }

    const policyMatch = url.match(/\/approvals\/policy\/([^/]+)$/);
    if (policyMatch && method === 'PUT') {
      const riskClass = policyMatch[1];
      if (
        (riskClass === 'DESTRUCTIVE' || riskClass === 'SECURITY_SENSITIVE') &&
        (body.autonomy_level === 'AUTO' || body.autonomy_level === 'SUPERVISED')
      ) {
        return new Response(JSON.stringify({ detail: { error: { code: 'policy_floor_violation' } } }), { status: 400 });
      }
      state.policies[riskClass] = body.autonomy_level;
      return new Response(
        JSON.stringify({ risk_class: riskClass, autonomy_level: body.autonomy_level, is_default: false }),
        { status: 200 },
      );
    }

    if (url.match(/\/approvals\/requests$/) && method === 'GET') {
      return new Response(JSON.stringify(state.requests), { status: 200 });
    }

    const decideMatch = url.match(/\/approvals\/requests\/([^/]+)\/decisions$/);
    if (decideMatch && method === 'POST') {
      const requestId = decideMatch[1];
      if (!body.rationale) {
        return new Response(JSON.stringify({ detail: { error: { code: 'rationale_required' } } }), { status: 400 });
      }
      const request = state.requests.find((r) => r.id === requestId);
      if (request) {
        request.status = body.decision === 'approve' ? 'approved' : 'rejected';
      }
      return new Response(
        JSON.stringify({ approver_id: 'u2', decision: body.decision, rationale: body.rationale, created_at: new Date(0).toISOString() }),
        { status: 201 },
      );
    }

    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;

  return state;
}

export function seedPendingRequest(state: MockApprovalsState, id: string, riskClass = 'EXTERNAL_WRITE') {
  const request: RequestSummaryDto = { id, risk_class: riskClass, status: 'pending', initiating_actor_id: 'u1', created_at: new Date(0).toISOString() };
  state.requests.push(request);
  return request;
}
