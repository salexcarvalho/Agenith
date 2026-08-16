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

export interface IdeaCommentDto {
  id: string;
  body: string;
  author_user_id: string;
  edited_at: string | null;
  deleted_at: string | null;
}

/** Idea comments have no dedicated list endpoint — parsed from the merged activity feed's
 * "comment" events, mirroring how the activity view already renders them (research.md
 * Decision 3). */
export function commentsFromActivity(events: ActivityEventDto[]): IdeaCommentDto[] {
  return events
    .filter((e) => e.type === 'comment')
    .map((e) => ({
      id: String(e.data.comment_id ?? ''),
      body: String(e.data.body ?? ''),
      author_user_id: e.actor_user_id,
      edited_at: (e.data.edited_at as string | null) ?? null,
      deleted_at: (e.data.deleted_at as string | null) ?? null,
    }));
}

/** Idea state machine (mirrors apps/api/src/agenith/ideas/domain/lifecycle_state_machine.py
 * exactly) — used only to avoid offering an obviously-invalid target in the UI; the server
 * remains the sole enforcement authority (spec FR-003). */
export const IDEA_STATE_TRANSITIONS: Record<string, string[]> = {
  DRAFT: ['PROPOSED', 'ARCHIVED'],
  PROPOSED: ['IN_REVIEW', 'ARCHIVED'],
  IN_REVIEW: ['APPROVED', 'REJECTED', 'ARCHIVED'],
  APPROVED: ['PLANNED', 'REJECTED', 'ARCHIVED'],
  PLANNED: ['IN_EXECUTION', 'ARCHIVED'],
  IN_EXECUTION: ['DONE', 'ARCHIVED'],
  DONE: [],
  REJECTED: [],
  ARCHIVED: [],
};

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

export async function updateIdea(
  ideaId: string,
  changes: { title?: string; description?: string | null; tags?: string[] },
): Promise<IdeaDto> {
  const response = await fetch(`/ideas/${ideaId}`, {
    method: 'PATCH',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(changes),
  });
  return handle<IdeaDto>(response);
}

export async function transitionIdea(ideaId: string, toState: string): Promise<{ id: string; state: string }> {
  const response = await fetch(`/ideas/${ideaId}/transition`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ to_state: toState }),
  });
  return handle<{ id: string; state: string }>(response);
}

export async function updateIdeaComment(ideaId: string, commentId: string, body: string): Promise<void> {
  const response = await fetch(`/ideas/${ideaId}/comments/${commentId}`, {
    method: 'PATCH',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ body }),
  });
  if (!response.ok) {
    throw new Error(`Edit comment failed: ${response.statusText}`);
  }
}

export async function deleteIdeaComment(ideaId: string, commentId: string): Promise<void> {
  const response = await fetch(`/ideas/${ideaId}/comments/${commentId}`, {
    method: 'DELETE',
    credentials: 'include',
  });
  if (!response.ok) {
    throw new Error(`Delete comment failed: ${response.statusText}`);
  }
}
