import { listIdeas, getIdeaActivity, type IdeaActivityEvent } from '../ideas/api';
import { listProjectBoards, listBoardTasks, getTaskActivity, type TaskActivityEvent } from '../tasks/api';

export interface ActivityItem {
  source: 'idea' | 'task';
  entityId: string;
  entityTitle: string;
  type: string;
  actor_user_id: string;
  timestamp: string;
}

/**
 * Reuses 006/007's existing per-entity activity-history endpoints (FR-012) — there is no
 * aggregated cross-entity feed endpoint (data-model.md), so the summary is assembled client-side
 * from each Idea's and Task's own activity, matching what Web would have to do against the same
 * contracts.
 */
export async function getProjectActivitySummary(projectId: string): Promise<ActivityItem[]> {
  const ideas = await listIdeas(projectId);
  const ideaEvents = await Promise.all(
    ideas.map(async (idea) => {
      const events: IdeaActivityEvent[] = await getIdeaActivity(idea.id);
      return events.map((e) => ({ source: 'idea' as const, entityId: idea.id, entityTitle: idea.title, type: e.type, actor_user_id: e.actor_user_id, timestamp: e.timestamp }));
    }),
  );

  const boards = await listProjectBoards(projectId);
  const taskEvents = await Promise.all(
    boards.map(async (board) => {
      const tasks = await listBoardTasks(board.id);
      const perTask = await Promise.all(
        tasks.map(async (task) => {
          const events: TaskActivityEvent[] = await getTaskActivity(task.id);
          return events.map((e) => ({ source: 'task' as const, entityId: task.id, entityTitle: task.title, type: e.type, actor_user_id: e.actor_user_id, timestamp: e.timestamp }));
        }),
      );
      return perTask.flat();
    }),
  );

  const all: ActivityItem[] = [...ideaEvents.flat(), ...taskEvents.flat()];
  all.sort((a, b) => (a.timestamp < b.timestamp ? 1 : -1));
  return all;
}
