import { useEffect, useState, type FormEvent } from 'react';
import { Link, useParams } from 'react-router';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { createIssueBatch, type IssueBatchResultDto } from '../integrations/github/api/githubClient';
import { createTask, deleteBoardColumn, fetchBoard, fetchBoardTasks, moveTask, updateBoardColumns, type BoardDto, type TaskDto } from './api/boardsClient';
import { lastPositionInColumn, rankBetween } from './ordering';

function ColumnSettings({ column, onSave, t }: { column: BoardDto['columns'][number]; onSave: (name: string, wipLimit: number | null) => Promise<void>; t: ReturnType<typeof useLocaleContext>['t'] }) {
  const [name, setName] = useState(column.name);
  const [wipLimit, setWipLimit] = useState(column.wip_limit?.toString() ?? '');
  return <form className="board-column-settings" onSubmit={(event) => { event.preventDefault(); onSave(name.trim(), wipLimit === '' ? null : Number(wipLimit)); }}>
    <label>{t.boardColumnNameLabel}<input aria-label={`${t.boardColumnNameLabel}: ${column.name}`} value={name} onChange={(event) => setName(event.target.value)} required /></label>
    <label>{t.boardColumnWipLabel}<input aria-label={`${t.boardColumnWipLabel}: ${column.name}`} type="number" min="1" value={wipLimit} onChange={(event) => setWipLimit(event.target.value)} /></label>
    <Button type="submit">{t.boardColumnSave}</Button>
  </form>;
}

export function BoardDetail() {
  const { t } = useLocaleContext();
  const { boardId } = useParams<{ boardId: string }>();
  const [board, setBoard] = useState<BoardDto | null>(null);
  const [tasks, setTasks] = useState<TaskDto[]>([]);
  const [columnName, setColumnName] = useState('');
  const [taskTitle, setTaskTitle] = useState('');
  const [taskColumnId, setTaskColumnId] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [selectedTaskIds, setSelectedTaskIds] = useState<Set<string>>(new Set());
  const [batchResult, setBatchResult] = useState<IssueBatchResultDto | null>(null);
  const [batchError, setBatchError] = useState<string | null>(null);
  const [batchBusy, setBatchBusy] = useState(false);

  async function reload() {
    if (!boardId) return;
    const [boardData, taskData] = await Promise.all([fetchBoard(boardId), fetchBoardTasks(boardId)]);
    setBoard(boardData);
    setTasks(taskData);
    setTaskColumnId((current) => current || boardData.columns[0]?.id || '');
  }

  useEffect(() => {
    reload();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [boardId]);

  async function handleMove(taskId: string, targetColumnId: string) {
    const position = rankBetween(lastPositionInColumn(tasks, targetColumnId), null);
    await moveTask(taskId, targetColumnId, position);
    await reload();
  }

  async function handleAddColumn(event: FormEvent) {
    event.preventDefault();
    if (!boardId || !board || !columnName.trim()) return;
    setError(null);
    try {
      await updateBoardColumns(boardId, [
        ...board.columns.map((column) => ({ id: column.id, name: column.name, position: column.position, wip_limit: column.wip_limit })),
        { name: columnName.trim() },
      ]);
      setColumnName('');
      await reload();
    } catch {
      setError(t.boardMutationError);
    }
  }

  async function handleDeleteColumn(columnId: string) {
    if (!boardId) return;
    setError(null);
    try {
      await deleteBoardColumn(boardId, columnId);
      await reload();
    } catch {
      setError(t.boardDeleteColumnError);
    }
  }

  async function handleUpdateColumn(columnId: string, name: string, wipLimit: number | null) {
    if (!boardId || !board) return;
    setError(null);
    try {
      await updateBoardColumns(boardId, board.columns.map((column) => ({
        id: column.id,
        name: column.id === columnId ? name : column.name,
        position: column.position,
        wip_limit: column.id === columnId ? wipLimit : column.wip_limit,
      })));
      await reload();
    } catch { setError(t.boardMutationError); }
  }

  function toggleTaskSelection(taskId: string) {
    setSelectedTaskIds((current) => {
      const next = new Set(current);
      if (next.has(taskId)) next.delete(taskId);
      else next.add(taskId);
      return next;
    });
  }

  async function handleIssueBatch() {
    const projectId = tasks[0]?.project_id;
    if (!projectId || selectedTaskIds.size === 0 || batchBusy) return;
    setBatchError(null);
    setBatchResult(null);
    setBatchBusy(true);
    try {
      const result = await createIssueBatch(projectId, [...selectedTaskIds]);
      setBatchResult(result);
      setSelectedTaskIds(new Set());
    } catch {
      setBatchError(t.githubBatchError);
    } finally {
      setBatchBusy(false);
    }
  }

  async function handleCreateTask(event: FormEvent) {
    event.preventDefault();
    if (!boardId || !taskTitle.trim() || !taskColumnId) return;
    setError(null);
    try {
      await createTask(boardId, { column_id: taskColumnId, title: taskTitle.trim() });
      setTaskTitle('');
      await reload();
    } catch {
      setError(t.taskCreateError);
    }
  }

  if (!board) {
    return (
      <section className="board-detail">
        <p className="state-loading" role="status">{t.boardDetailLoading}</p>
      </section>
    );
  }

  return (
    <section className="board-detail">
      <h1>{board.name}</h1>
      <Link className="board-gantt-link" to={`/boards/${board.id}/gantt`}>{t.ganttOpenLink}</Link>
      <div className="board-authoring">
        <form className="inline-create-form" onSubmit={handleAddColumn}>
          <label>{t.boardColumnNameLabel}<input value={columnName} onChange={(event) => setColumnName(event.target.value)} required /></label>
          <Button type="submit">{t.boardAddColumn}</Button>
        </form>
        {board.columns.length > 0 && (
          <form className="inline-create-form" onSubmit={handleCreateTask}>
            <label>{t.taskTitleLabel}<input value={taskTitle} onChange={(event) => setTaskTitle(event.target.value)} required /></label>
            <label>{t.taskColumnLabel}<select value={taskColumnId} onChange={(event) => setTaskColumnId(event.target.value)}>{board.columns.map((column) => <option key={column.id} value={column.id}>{column.name}</option>)}</select></label>
            <Button type="submit">{t.taskCreateSubmit}</Button>
          </form>
        )}
      </div>
      {error && <p role="alert">{error}</p>}
      {selectedTaskIds.size > 0 && (
        <div className="board-batch-bar">
          <Button onClick={handleIssueBatch} disabled={batchBusy}>{t.githubBatchAction} ({selectedTaskIds.size})</Button>
          <Button variant="secondary" onClick={() => setSelectedTaskIds(new Set())}>{t.githubBatchClear}</Button>
        </div>
      )}
      {batchError && <p role="alert">{batchError}</p>}
      {batchResult?.status === 'pending_approval' && <p role="status">{t.githubBatchPendingApproval}</p>}
      {batchResult?.status === 'completed' && (
        <section className="board-batch-outcomes">
          <h2>{t.githubBatchOutcomesTitle}</h2>
          <ul>
            {batchResult.outcomes.map((outcome) => {
              const task = tasks.find((candidate) => candidate.id === outcome.task_id);
              return (
                <li key={outcome.task_id}>
                  <span>{task?.title ?? outcome.task_id}</span>{' '}
                  {outcome.status === 'created'
                    ? (outcome.issue_url
                      ? <a href={outcome.issue_url} target="_blank" rel="noreferrer">{t.githubBatchOutcomeCreated}</a>
                      : <span>{t.githubBatchOutcomeCreated}</span>)
                    : <span>{t.githubBatchOutcomeFailed}{outcome.error ? ` — ${outcome.error}` : ''}</span>}
                </li>
              );
            })}
          </ul>
        </section>
      )}
      <div className="board-columns">
        {board.columns.map((column) => {
          const columnTasks = tasks
            .filter((task) => task.column_id === column.id)
            .sort((a, b) => (a.position < b.position ? -1 : 1));
          return (
            <div className="board-column" key={column.id}>
              <h2>{column.name}</h2>
              <ColumnSettings column={column} onSave={(name, wipLimit) => handleUpdateColumn(column.id, name, wipLimit)} t={t} />
              <Button variant="danger" onClick={() => handleDeleteColumn(column.id)}>{t.boardDeleteColumn}</Button>
              {columnTasks.length === 0 ? (
                <p className="state-empty">{t.boardColumnEmpty}</p>
              ) : (
                <ul>
                  {columnTasks.map((task) => (
                    <li key={task.id}>
                      <input
                        type="checkbox"
                        aria-label={`${t.githubBatchSelectTask}: ${task.title}`}
                        checked={selectedTaskIds.has(task.id)}
                        onChange={() => toggleTaskSelection(task.id)}
                      />
                      <Link to={`/tasks/${task.id}`}>{task.title}</Link>
                      <select
                        aria-label={t.boardTaskMoveLabel}
                        value={column.id}
                        onChange={(e) => handleMove(task.id, e.target.value)}
                      >
                        {board.columns.map((target) => (
                          <option key={target.id} value={target.id}>
                            {target.name}
                          </option>
                        ))}
                      </select>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          );
        })}
      </div>
    </section>
  );
}
