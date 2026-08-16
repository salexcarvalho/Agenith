import { apiFetch } from '../api/client';
import { getTask } from '../tasks/api';

export interface PushDeepLink { entity_type: string; entity_id: string; project_id: string; }
interface SwitcherProject { id: string; workspace_id: string; }
interface Workspace { id: string; organization_id: string; }

/** Resolves every parent identifier before navigating; no invented route segment is accepted. */
export async function resolveDeepLinkPath(deepLink: PushDeepLink): Promise<string> {
  const projects = await apiFetch<SwitcherProject[]>('/projects/switcher');
  const project = projects.find((candidate) => candidate.id === deepLink.project_id);
  if (!project) throw new Error('project_context_not_found');
  const workspace = await apiFetch<Workspace>(`/workspaces/${project.workspace_id}`);
  const base = `/organizations/${workspace.organization_id}/workspaces/${workspace.id}/projects/${project.id}`;
  switch (deepLink.entity_type) {
    case 'idea': return `${base}/ideas/${deepLink.entity_id}`;
    case 'task': {
      const task = await getTask(deepLink.entity_id);
      return `${base}/boards/${task.board_id}/tasks/${task.id}`;
    }
    case 'approval': return `${base}/approvals/${deepLink.entity_id}`;
    default: return base;
  }
}
