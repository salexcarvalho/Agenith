export interface LaneDto {
  id: string;
  canvas_id: string;
  name: string;
  position: string;
}

export interface CardDto {
  id: string;
  idea_id: string;
  idea_title: string;
  idea_state: string;
  position_x: number;
  position_y: number;
  ai_validation_ref: string | null;
  updated_at: string;
  lane_id: string | null;
}

export interface EdgeDto {
  id: string;
  from_card_id: string;
  to_card_id: string;
}

export interface CanvasDto {
  canvas_id: string;
  lanes: LaneDto[];
  cards: CardDto[];
  edges: EdgeDto[];
}

async function handle<T>(response: Response): Promise<T> {
  if (!response.ok) {
    throw new Error(`Brainstorm request failed: ${response.statusText}`);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return response.json();
}

export async function fetchCanvas(projectId: string, ideaState?: string): Promise<CanvasDto> {
  const query = ideaState ? `?idea_state=${encodeURIComponent(ideaState)}` : '';
  const response = await fetch(`/projects/${projectId}/brainstorm/canvas${query}`, {
    credentials: 'include',
  });
  return handle<CanvasDto>(response);
}

export async function createCardNewIdea(
  projectId: string,
  args: { positionX: number; positionY: number; title: string; description?: string; tags?: string[] },
): Promise<CardDto> {
  const response = await fetch(`/projects/${projectId}/brainstorm/cards`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      position_x: args.positionX,
      position_y: args.positionY,
      idea: { mode: 'new', title: args.title, description: args.description, tags: args.tags },
    }),
  });
  return handle<CardDto>(response);
}

export async function createCardExistingIdea(
  projectId: string,
  args: { positionX: number; positionY: number; ideaId: string },
): Promise<CardDto> {
  const response = await fetch(`/projects/${projectId}/brainstorm/cards`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      position_x: args.positionX,
      position_y: args.positionY,
      idea: { mode: 'existing', idea_id: args.ideaId },
    }),
  });
  return handle<CardDto>(response);
}

export async function moveCard(
  projectId: string,
  cardId: string,
  args: { positionX: number; positionY: number },
): Promise<CardDto> {
  const response = await fetch(`/projects/${projectId}/brainstorm/cards/${cardId}`, {
    method: 'PATCH',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ position_x: args.positionX, position_y: args.positionY }),
  });
  return handle<CardDto>(response);
}

export async function removeCard(projectId: string, cardId: string): Promise<void> {
  const response = await fetch(`/projects/${projectId}/brainstorm/cards/${cardId}`, {
    method: 'DELETE',
    credentials: 'include',
  });
  return handle<void>(response);
}

export async function createEdge(
  projectId: string,
  args: { fromCardId: string; toCardId: string },
): Promise<EdgeDto> {
  const response = await fetch(`/projects/${projectId}/brainstorm/edges`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ from_card_id: args.fromCardId, to_card_id: args.toCardId }),
  });
  return handle<EdgeDto>(response);
}

export async function removeEdge(projectId: string, edgeId: string): Promise<void> {
  const response = await fetch(`/projects/${projectId}/brainstorm/edges/${edgeId}`, {
    method: 'DELETE',
    credentials: 'include',
  });
  return handle<void>(response);
}

export async function createLane(projectId: string, name: string): Promise<LaneDto> {
  const response = await fetch(`/projects/${projectId}/brainstorm/lanes`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name }),
  });
  return handle<LaneDto>(response);
}

export async function renameLane(projectId: string, laneId: string, name: string, position: string): Promise<LaneDto> {
  const response = await fetch(`/projects/${projectId}/brainstorm/lanes/${laneId}`, {
    method: 'PATCH',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name, position }),
  });
  return handle<LaneDto>(response);
}

export async function deleteLane(projectId: string, laneId: string): Promise<void> {
  const response = await fetch(`/projects/${projectId}/brainstorm/lanes/${laneId}`, {
    method: 'DELETE',
    credentials: 'include',
  });
  return handle<void>(response);
}

export async function assignCardLane(projectId: string, cardId: string, laneId: string | null): Promise<CardDto> {
  const response = await fetch(`/projects/${projectId}/brainstorm/cards/${cardId}/lane`, {
    method: 'PATCH',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ lane_id: laneId }),
  });
  return handle<CardDto>(response);
}
