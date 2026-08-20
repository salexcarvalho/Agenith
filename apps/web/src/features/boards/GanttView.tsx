import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { fetchBoard, fetchBoardDependencies, fetchBoardTasks, type BoardDto, type DependencyEdgeDto, type TaskDto } from './api/boardsClient';
import { barGeometry, dayLabels, ganttRange, isMilestonePoint, isScheduled } from './gantt';

/** Feature 035 — read-only Gantt over the board's tasks (034 fields + 007 dependencies).
 * Editing stays on the task detail; rows navigate there. */
export function GanttView() {
  const { t } = useLocaleContext();
  const { boardId } = useParams<{ boardId: string }>();
  const [board, setBoard] = useState<BoardDto | null>(null);
  const [tasks, setTasks] = useState<TaskDto[]>([]);
  const [edges, setEdges] = useState<DependencyEdgeDto[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!boardId) return;
    setLoading(true);
    Promise.all([fetchBoard(boardId), fetchBoardTasks(boardId), fetchBoardDependencies(boardId)])
      .then(([boardData, taskData, edgeData]) => {
        setBoard(boardData);
        setTasks(taskData);
        setEdges(edgeData);
      })
      .catch(() => setBoard(null))
      .finally(() => setLoading(false));
  }, [boardId]);

  if (loading) return <section className="gantt-view"><p className="state-loading" role="status">{t.ganttLoading}</p></section>;
  if (!board) return <section className="gantt-view"><p role="alert">{t.boardMutationError}</p></section>;

  const titleById = new Map(tasks.map((task) => [task.id, task.title]));
  const blockedBy = new Map<string, string[]>();
  const blocks = new Map<string, string[]>();
  for (const edge of edges) {
    blockedBy.set(edge.blocked_task_id, [...(blockedBy.get(edge.blocked_task_id) ?? []), edge.blocking_task_id]);
    blocks.set(edge.blocking_task_id, [...(blocks.get(edge.blocking_task_id) ?? []), edge.blocked_task_id]);
  }

  const ordered = [...tasks].sort((a, b) =>
    a.column_id === b.column_id ? (a.position < b.position ? -1 : 1) : (a.column_id < b.column_id ? -1 : 1),
  );
  const scheduled = ordered.filter(isScheduled);
  const unscheduled = ordered.filter((task) => !isScheduled(task));
  const range = ganttRange(scheduled);

  return (
    <section className="gantt-view">
      <Link to={`/boards/${board.id}`}>{t.ganttBackToBoard}</Link>
      <h1>{t.ganttTitle}: {board.name}</h1>
      {!range ? (
        <p className="state-empty">{t.ganttEmpty}</p>
      ) : (
        <div className="gantt-grid-wrapper">
          <div className="gantt-grid" style={{ ['--gantt-days' as string]: range.days }}>
            <div className="gantt-header-row" style={{ display: 'grid', gridTemplateColumns: `repeat(${range.days}, minmax(2.5rem, 1fr))` }}>
              {dayLabels(range).map((label, index) => <span className="gantt-day-label" key={`${label}-${index}`}>{label}</span>)}
            </div>
            {scheduled.map((task) => {
              const geometry = barGeometry(task, range)!;
              const blockers = (blockedBy.get(task.id) ?? []).map((id) => titleById.get(id) ?? id);
              const blocking = (blocks.get(task.id) ?? []).map((id) => titleById.get(id) ?? id);
              return (
                <div className="gantt-row" key={task.id}>
                  <Link className="gantt-task-title" to={`/tasks/${task.id}`}>{task.title}</Link>
                  {(blockers.length > 0 || blocking.length > 0) && (
                    <span className="gantt-deps">
                      {blockers.length > 0 && <span>{t.ganttBlockedBy}: {blockers.join(', ')}</span>}
                      {blocking.length > 0 && <span> {t.ganttBlocks}: {blocking.join(', ')}</span>}
                    </span>
                  )}
                  <div className="gantt-lane" style={{ display: 'grid', gridTemplateColumns: `repeat(${range.days}, minmax(2.5rem, 1fr))` }}>
                    {isMilestonePoint(task) ? (
                      <span className="gantt-milestone" style={{ gridColumn: `${geometry.column} / span 1` }} aria-label={`${t.taskMilestoneLabel}: ${task.title}`}>◆</span>
                    ) : (
                      <div className="gantt-bar" style={{ gridColumn: `${geometry.column} / span ${geometry.span}` }} data-testid={`gantt-bar-${task.id}`}>
                        <div className="gantt-bar-progress" style={{ width: `${task.progress ?? 0}%` }} aria-label={`${t.taskProgressLabel}: ${task.progress ?? 0}`} />
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}
      {unscheduled.length > 0 && (
        <section className="gantt-unscheduled">
          <h2>{t.ganttUnscheduled}</h2>
          <ul>{unscheduled.map((task) => <li key={task.id}><Link to={`/tasks/${task.id}`}>{task.title}</Link></li>)}</ul>
        </section>
      )}
    </section>
  );
}
