import { apiFetch } from '../api/client';

export interface IdeaListItem {
  id: string;
  title: string;
  state: string;
  tags: string[];
  created_by: string;
  created_at: string;
}

export interface Idea {
  id: string;
  project_id: string;
  title: string;
  description: string | null;
  tags: string[];
  state: string;
  created_by: string;
  created_at: string;
  updated_at: string;
}

export interface IdeaActivityEvent {
  type: 'created' | 'transition' | 'comment';
  actor_user_id: string;
  timestamp: string;
  data: Record<string, unknown>;
}

export function listIdeas(projectId: string): Promise<IdeaListItem[]> {
  return apiFetch<{ ideas: IdeaListItem[] }>(`/projects/${projectId}/ideas`).then((r) => r.ideas);
}

export function getIdea(ideaId: string): Promise<Idea> {
  return apiFetch(`/ideas/${ideaId}`);
}

export function createIdea(projectId: string, title: string, description?: string): Promise<Idea> {
  return apiFetch(`/projects/${projectId}/ideas`, { method: 'POST', body: { title, description } });
}

export function updateIdea(ideaId: string, fields: { title?: string; description?: string; tags?: string[] }): Promise<Idea> {
  return apiFetch(`/ideas/${ideaId}`, { method: 'PATCH', body: fields });
}

export function getIdeaActivity(ideaId: string): Promise<IdeaActivityEvent[]> {
  return apiFetch<{ events: IdeaActivityEvent[] }>(`/ideas/${ideaId}/activity`).then((r) => r.events);
}

export function addIdeaComment(ideaId: string, body: string): Promise<{ id: string; body: string }> {
  return apiFetch(`/ideas/${ideaId}/comments`, { method: 'POST', body: { body } });
}
