import type {
  AgentDto,
  EnablementDto,
  GrantDto,
  MemoryRecordDto,
  RunSummaryDto,
  RunTimelineDto,
} from '../../src/features/agents/api/agentsClient';

const CATALOG: AgentDto[] = [
  { id: 'idea-analyst', name: 'Idea Analyst', version: '1.0.0', skills: [{ id: 'analyze_idea', name: 'Analyze Idea', risk_class: 'GENERATE' }] },
  { id: 'security-reviewer', name: 'Security Reviewer', version: '1.0.0', skills: [{ id: 'review_security', name: 'Review Security', risk_class: 'GENERATE' }] },
];

interface MockAgentsState {
  enablements: EnablementDto[];
  runs: RunSummaryDto[];
  timelines: Record<string, RunTimelineDto>;
  memory: MemoryRecordDto[];
  grants: GrantDto[];
}

let counter = 0;

/** Mocks every agents endpoint against an in-memory store, project id fixed at "proj1". */
export function mockAgentsFetch(): MockAgentsState {
  const state: MockAgentsState = { enablements: [], runs: [], timelines: {}, memory: [], grants: [] };

  global.fetch = (async (input: RequestInfo | URL, init?: RequestInit) => {
    const url = typeof input === 'string' ? input : input.toString();
    const method = init?.method ?? 'GET';
    const body = init?.body ? JSON.parse(init.body as string) : undefined;

    if (url.endsWith('/agents/catalog') && method === 'GET') {
      return new Response(JSON.stringify(CATALOG), { status: 200 });
    }

    if (url.match(/\/agents\/enablements$/) && method === 'GET') {
      return new Response(JSON.stringify(state.enablements), { status: 200 });
    }

    const enablementMatch = url.match(/\/agents\/enablements\/([^/]+)$/);
    if (enablementMatch && method === 'PATCH') {
      const agentId = enablementMatch[1];
      const existing = state.enablements.find((e) => e.agent_id === agentId);
      const enablement: EnablementDto = {
        agent_id: agentId,
        enabled: body.enabled,
        enabled_by: 'u1',
        updated_at: new Date(0).toISOString(),
      };
      if (existing) {
        existing.enabled = body.enabled;
      } else {
        state.enablements.push(enablement);
      }
      return new Response(JSON.stringify(enablement), { status: 200 });
    }

    if (url.match(/\/agents\/runs$/) && method === 'POST') {
      const enabled = state.enablements.find((e) => e.agent_id === body.agent_id && e.enabled);
      if (!enabled) {
        return new Response(JSON.stringify({ error: { code: 'agent_not_enabled' } }), { status: 400 });
      }
      counter += 1;
      const run: RunSummaryDto = {
        id: `run-${counter}`,
        status: 'completed',
        agent_id: body.agent_id,
        skill_id: body.skill_id ?? null,
        requested_by: 'u1',
        created_at: new Date(0).toISOString(),
      };
      state.runs.push(run);
      state.timelines[run.id] = {
        ...run,
        model_provider: null,
        model_id: null,
        request_content: body.request_content,
        context_summary: 'No Ideas exist in this Project yet.',
        final_outcome_summary: 'Run completed successfully.',
        steps: [
          {
            id: `step-${counter}`,
            sequence: 1,
            kind: 'agent_action',
            description: 'Idea Analyst processed the request',
            status: 'completed',
            usage_record_id: null,
          },
        ],
        artifacts: [
          { id: `artifact-${counter}`, step_id: `step-${counter}`, kind: 'text_suggestion', content: 'Advisory output' },
        ],
      };
      return new Response(JSON.stringify(run), { status: 201 });
    }

    if (url.match(/\/agents\/runs$/) && method === 'GET') {
      return new Response(JSON.stringify(state.runs), { status: 200 });
    }

    const timelineMatch = url.match(/\/agents\/runs\/([^/]+)$/);
    if (timelineMatch && method === 'GET') {
      const timeline = state.timelines[timelineMatch[1]];
      return new Response(JSON.stringify(timeline), { status: timeline ? 200 : 404 });
    }

    if (url.match(/\/memory$/) && method === 'GET') {
      return new Response(JSON.stringify(state.memory), { status: 200 });
    }

    if (url.match(/\/memory\/grants$/) && method === 'GET') {
      return new Response(JSON.stringify(state.grants), { status: 200 });
    }

    if (url.endsWith('/memory/grants') && method === 'POST') {
      counter += 1;
      const grant: GrantDto = {
        id: `grant-${counter}`,
        source_project_id: body.source_project_id,
        target_project_id: body.target_project_id,
        granted_by: 'u1',
        reason: body.reason,
        created_at: new Date(0).toISOString(),
        revoked_at: null,
      };
      state.grants.push(grant);
      return new Response(JSON.stringify(grant), { status: 201 });
    }

    const revokeMatch = url.match(/\/memory\/grants\/([^/]+)$/);
    if (revokeMatch && method === 'DELETE') {
      const grant = state.grants.find((g) => g.id === revokeMatch[1]);
      if (grant) {
        grant.revoked_at = new Date(0).toISOString();
      }
      return new Response(null, { status: 204 });
    }

    if (url.match(/\/memory\/retention-policy$/) && method === 'PUT') {
      return new Response(JSON.stringify({ project_id: 'proj1', window_days: body.window_days }), { status: 200 });
    }

    return new Response(JSON.stringify({}), { status: 200 });
  }) as typeof fetch;

  return state;
}
