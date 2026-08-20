import { fetchBoardTasks, fetchProjectBoards, type TaskDto } from '../../boards/api/boardsClient';

export interface ChecklistItemDto { id: string; text: string; completed: boolean; position: string }
export interface CommentDto { id: string; task_id: string; author_user_id: string; body: string; created_at: string; edited_at: string | null; deleted_at: string | null }
export interface DependencyDto { id: string; blocking_task_id: string; blocked_task_id: string }
export interface ActivityEventDto { type: string; actor_user_id: string; timestamp: string; data: Record<string, unknown> }

async function handle<T>(response: Response): Promise<T> {
  if (!response.ok) throw new Error(`Task request failed: ${response.status}`);
  return response.json();
}

async function taskFetch<T>(path: string, init?: RequestInit): Promise<T> {
  return handle<T>(await fetch(path, { credentials: 'include', ...init, headers: init?.body ? { 'Content-Type': 'application/json', ...init.headers } : init?.headers }));
}

export const fetchTask = (taskId: string) => taskFetch<TaskDto>(`/tasks/${taskId}`);
export interface ScheduleUpdate {
  start_date?: string | null;
  due_date?: string | null;
  estimate_days?: number | null;
  milestone?: boolean;
  progress?: number;
}
export const updateTaskSchedule = (taskId: string, body: ScheduleUpdate) => taskFetch<TaskDto>(`/tasks/${taskId}`, { method: 'PATCH', body: JSON.stringify(body) });
export const updateTask = (taskId: string, body: { title: string; description: string | null; priority: string | null; due_date: string | null; labels: string[] }) => taskFetch<TaskDto>(`/tasks/${taskId}`, { method: 'PATCH', body: JSON.stringify(body) });
export const fetchChecklist = async (taskId: string) => (await taskFetch<{ items: ChecklistItemDto[] }>(`/tasks/${taskId}/checklist`)).items;
export const addChecklistItem = (taskId: string, text: string) => taskFetch<ChecklistItemDto>(`/tasks/${taskId}/checklist`, { method: 'POST', body: JSON.stringify({ text }) });
export const updateChecklistItem = (taskId: string, itemId: string, completed: boolean) => taskFetch<ChecklistItemDto>(`/tasks/${taskId}/checklist/${itemId}`, { method: 'PATCH', body: JSON.stringify({ completed }) });
export const fetchComments = async (taskId: string) => (await taskFetch<{ comments: CommentDto[] }>(`/tasks/${taskId}/comments`)).comments;
export const addTaskComment = (taskId: string, body: string) => taskFetch<CommentDto>(`/tasks/${taskId}/comments`, { method: 'POST', body: JSON.stringify({ body }) });
export const updateTaskComment = (taskId: string, commentId: string, body: string) => taskFetch<CommentDto>(`/tasks/${taskId}/comments/${commentId}`, { method: 'PATCH', body: JSON.stringify({ body }) });
export const deleteTaskComment = (taskId: string, commentId: string) => taskFetch<{ status: string }>(`/tasks/${taskId}/comments/${commentId}`, { method: 'DELETE' });
export const fetchDependencies = async (taskId: string) => (await taskFetch<{ dependencies: DependencyDto[] }>(`/tasks/${taskId}/dependencies`)).dependencies;
export const addTaskDependency = (taskId: string, blockedTaskId: string) => taskFetch<DependencyDto>(`/tasks/${taskId}/dependencies`, { method: 'POST', body: JSON.stringify({ blocked_task_id: blockedTaskId }) });
export const fetchTaskActivity = async (taskId: string) => (await taskFetch<{ events: ActivityEventDto[] }>(`/tasks/${taskId}/activity`)).events;

export interface TaskWithBoardDto extends TaskDto {
  board_name: string;
}

/** No project-wide "all tasks" endpoint exists (every task endpoint is board-scoped, spec 007) —
 * this aggregates client-side across the project's boards rather than inventing one. */
export async function fetchProjectTasks(projectId: string): Promise<TaskWithBoardDto[]> {
  const boards = await fetchProjectBoards(projectId);
  const perBoard = await Promise.all(
    boards.map(async (board) => {
      const tasks = await fetchBoardTasks(board.id);
      return tasks.map((task) => ({ ...task, board_name: board.name }));
    }),
  );
  return perBoard.flat();
}
