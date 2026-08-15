import { apiFetch } from '../api/client';

export interface RunSummary {
  id: string;
  status: string;
  agent_id: string;
  skill_id: string | null;
  requested_by: string;
  created_at: string;
}

export interface RunArtifact {
  id: string;
  step_id: string;
  kind: string;
  content: string;
}

export interface RunTimeline extends RunSummary {
  model_provider: string | null;
  model_id: string | null;
  request_content: string;
  context_summary: string | null;
  final_outcome_summary: string | null;
  steps: unknown[];
  artifacts: RunArtifact[];
}

export function startRun(projectId: string, agentId: string, skillId: string, requestContent: string): Promise<RunSummary> {
  return apiFetch(`/projects/${projectId}/agents/runs`, {
    method: 'POST',
    body: { agent_id: agentId, skill_id: skillId, request_content: requestContent },
  });
}

export function getRun(projectId: string, runId: string): Promise<RunTimeline> {
  return apiFetch(`/projects/${projectId}/agents/runs/${runId}`);
}
