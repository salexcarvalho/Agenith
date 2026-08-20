export interface BoardListItemDto {
  id: string;
  name: string;
  created_at: string;
}

export interface ColumnDto {
  id: string;
  name: string;
  position: string;
  wip_limit: number | null;
}

export interface BoardDto {
  id: string;
  name: string;
  columns: ColumnDto[];
}

export interface TaskDto {
  id: string;
  project_id: string;
  board_id: string;
  column_id: string;
  title: string;
  description: string | null;
  priority: string | null;
  due_date: string | null;
  labels: string[];
  task_type: string;
  idea_id: string | null;
  position: string;
  reporter_id: string;
  assignee_ids: string[];
  created_at: string;
  updated_at: string;
  start_date?: string | null;
  estimate_days?: number | null;
  milestone?: boolean;
  progress?: number;
  branch_suggestion?: string;
}

async function handle<T>(response: Response): Promise<T> {
  if (!response.ok) {
    throw new Error(`Boards request failed: ${response.statusText}`);
  }
  return response.json();
}

export async function fetchProjectBoards(projectId: string): Promise<BoardListItemDto[]> {
  const response = await fetch(`/projects/${projectId}/boards`, { credentials: 'include' });
  const body = await handle<{ boards: BoardListItemDto[] }>(response);
  return body.boards;
}

export async function createBoard(projectId: string, name: string): Promise<BoardDto> {
  const response = await fetch(`/projects/${projectId}/boards`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name }),
  });
  return handle<BoardDto>(response);
}

export async function fetchBoard(boardId: string): Promise<BoardDto> {
  const response = await fetch(`/boards/${boardId}`, { credentials: 'include' });
  return handle<BoardDto>(response);
}

export async function fetchBoardTasks(boardId: string): Promise<TaskDto[]> {
  const response = await fetch(`/boards/${boardId}/tasks`, { credentials: 'include' });
  return handle<TaskDto[]>(response);
}

export async function moveTask(
  taskId: string,
  columnId: string,
  position: string,
): Promise<{ id: string; column_id: string; position: string }> {
  const response = await fetch(`/tasks/${taskId}/move`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ column_id: columnId, position }),
  });
  return handle(response);
}

export async function updateBoardColumns(
  boardId: string,
  columns: Array<{ id?: string; name: string; position?: string; wip_limit?: number | null }>,
): Promise<ColumnDto[]> {
  const response = await fetch(`/boards/${boardId}/columns`, {
    method: 'PATCH',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ columns }),
  });
  const body = await handle<{ columns: ColumnDto[] }>(response);
  return body.columns;
}

export async function deleteBoardColumn(boardId: string, columnId: string): Promise<void> {
  const response = await fetch(`/boards/${boardId}/columns/${columnId}`, {
    method: 'DELETE',
    credentials: 'include',
  });
  await handle<{ status: string }>(response);
}

export async function createTask(
  boardId: string,
  input: { column_id: string; title: string; description?: string },
): Promise<TaskDto> {
  const response = await fetch(`/boards/${boardId}/tasks`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(input),
  });
  return handle<TaskDto>(response);
}

export interface DependencyEdgeDto {
  blocking_task_id: string;
  blocked_task_id: string;
}

/** Feature 035: bulk dependency edges for a board's Gantt view. */
export async function fetchBoardDependencies(boardId: string): Promise<DependencyEdgeDto[]> {
  const response = await fetch(`/boards/${boardId}/dependencies`, { credentials: 'include' });
  const body = await handle<{ edges: DependencyEdgeDto[] }>(response);
  return body.edges;
}
