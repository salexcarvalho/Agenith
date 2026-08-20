/** Client for task-plan routes (feature 031, contracts/task-plan-api.md). */

export interface TaskPlanEntryDto {
  id: string;
  position: number;
  title: string;
  description: string;
  priority: 'LOW' | 'MEDIUM' | 'HIGH' | null;
  removed: boolean;
  created_task_id: string | null;
}

export interface TaskPlanDto {
  id: string;
  specification_id: string;
  run_id: string;
  status: 'generating' | 'proposed' | 'applied' | 'superseded' | 'dismissed' | 'failed';
  generated_by: string;
  applied_by: string | null;
  board_id: string | null;
  column_id: string | null;
  approval_request_id: string | null;
  created_at: string;
  entries: TaskPlanEntryDto[];
}

export interface BlockedPlanApplyDto {
  approval_request_id: string;
}

export interface ApplyPlanResultDto {
  created_task_ids: string[];
  plan: TaskPlanDto;
}

export class TaskPlanRequestError extends Error {
  constructor(public code: string) {
    super(code);
  }
}

async function handle<T>(response: Response): Promise<T> {
  if (!response.ok) {
    let code = 'generic';
    try {
      const body = await response.json();
      code = body?.detail?.error?.code ?? 'generic';
    } catch {
      // non-JSON body
    }
    throw new TaskPlanRequestError(code);
  }
  return response.json();
}

export async function generateTaskPlan(projectId: string, ideaId: string): Promise<TaskPlanDto> {
  const response = await fetch(`/projects/${projectId}/ideas/${ideaId}/task-plans`, {
    method: 'POST',
    credentials: 'include',
  });
  return handle<TaskPlanDto>(response);
}

export async function listTaskPlans(projectId: string, ideaId: string): Promise<TaskPlanDto[]> {
  const response = await fetch(`/projects/${projectId}/ideas/${ideaId}/task-plans`, {
    credentials: 'include',
  });
  return handle<TaskPlanDto[]>(response);
}

export async function editTaskPlanEntry(
  projectId: string,
  planId: string,
  entryId: string,
  patch: Partial<Pick<TaskPlanEntryDto, 'title' | 'description' | 'priority' | 'removed'>>,
): Promise<TaskPlanEntryDto> {
  const response = await fetch(`/projects/${projectId}/task-plans/${planId}/entries/${entryId}`, {
    method: 'PATCH',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(patch),
  });
  return handle<TaskPlanEntryDto>(response);
}

export async function applyTaskPlan(
  projectId: string,
  planId: string,
  boardId: string,
  columnId: string,
): Promise<ApplyPlanResultDto | BlockedPlanApplyDto> {
  const response = await fetch(`/projects/${projectId}/task-plans/${planId}/apply`, {
    method: 'POST',
    credentials: 'include',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ board_id: boardId, column_id: columnId }),
  });
  if (response.status === 202) {
    return (await response.json()) as BlockedPlanApplyDto;
  }
  return handle<ApplyPlanResultDto>(response);
}

export function isBlockedPlanApply(
  result: ApplyPlanResultDto | BlockedPlanApplyDto,
): result is BlockedPlanApplyDto {
  return 'approval_request_id' in result && !('plan' in result);
}

export async function dismissTaskPlan(projectId: string, planId: string): Promise<TaskPlanDto> {
  const response = await fetch(`/projects/${projectId}/task-plans/${planId}/dismiss`, {
    method: 'POST',
    credentials: 'include',
  });
  return handle<TaskPlanDto>(response);
}
