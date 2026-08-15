import { apiFetch } from '../api/client';

export interface BoardColumn {
  id: string;
  name: string;
  position: string;
  wip_limit: number | null;
}

export interface Board {
  id: string;
  name: string;
  columns: BoardColumn[];
}

export interface BoardListItem {
  id: string;
  name: string;
  created_at: string;
}

export interface Task {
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
}

export interface TaskActivityEvent {
  type: 'created' | 'moved' | 'checklist' | 'comment' | 'dependency';
  actor_user_id: string;
  timestamp: string;
  data: Record<string, unknown>;
}

export function listProjectBoards(projectId: string): Promise<BoardListItem[]> {
  return apiFetch<{ boards: BoardListItem[] }>(`/projects/${projectId}/boards`).then((r) => r.boards);
}

export function getBoard(boardId: string): Promise<Board> {
  return apiFetch(`/boards/${boardId}`);
}

export function listBoardTasks(boardId: string): Promise<Task[]> {
  return apiFetch(`/boards/${boardId}/tasks`);
}

export function getTask(taskId: string): Promise<Task> {
  return apiFetch(`/tasks/${taskId}`);
}

export function updateTask(taskId: string, fields: { title?: string; description?: string; priority?: string; labels?: string[] }): Promise<Task> {
  return apiFetch(`/tasks/${taskId}`, { method: 'PATCH', body: fields });
}

export interface MoveTaskResult {
  id: string;
  column_id: string;
  position: string;
}

export function moveTask(taskId: string, columnId: string, position: string): Promise<MoveTaskResult> {
  return apiFetch(`/tasks/${taskId}/move`, { method: 'POST', body: { column_id: columnId, position } });
}

export function getTaskActivity(taskId: string): Promise<TaskActivityEvent[]> {
  return apiFetch<{ events: TaskActivityEvent[] }>(`/tasks/${taskId}/activity`).then((r) => r.events);
}

export function addTaskComment(taskId: string, body: string): Promise<{ id: string; body: string }> {
  return apiFetch(`/tasks/${taskId}/comments`, { method: 'POST', body: { body } });
}
