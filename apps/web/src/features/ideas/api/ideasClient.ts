export interface IdeaDto {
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

export interface IdeaListItemDto {
  id: string;
  title: string;
  state: string;
  tags: string[];
  created_by: string;
  created_at: string;
}

export interface ActivityEventDto {
  type: string;
  actor_user_id: string;
  timestamp: string;
  data: Record<string, unknown>;
}

async function handle<T>(response: Response): Promise<T> {
  if (!response.ok) {
    throw new Error(`Ideas request failed: ${response.statusText}`);
  }
  return response.json();
}

export async function fetchProjectIdeas(projectId: string): Promise<IdeaListItemDto[]> {
  const response = await fetch(`/projects/${projectId}/ideas`, { credentials: 'include' });
  const body = await handle<{ ideas: IdeaListItemDto[] }>(response);
  return body.ideas;
}

export async function fetchIdea(ideaId: string): Promise<IdeaDto> {
  const response = await fetch(`/ideas/${ideaId}`, { credentials: 'include' });
  return handle<IdeaDto>(response);
}

export async function fetchIdeaActivity(ideaId: string): Promise<ActivityEventDto[]> {
  const response = await fetch(`/ideas/${ideaId}/activity`, { credentials: 'include' });
  const body = await handle<{ events: ActivityEventDto[] }>(response);
  return body.events;
}

export async function addIdeaComment(ideaId: string, body: string): Promise<void> {
  const response = await fetch(`/ideas/${ideaId}/comments`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ body }),
  });
  if (!response.ok) {
    throw new Error(`Add comment failed: ${response.statusText}`);
  }
}
