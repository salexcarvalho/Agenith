import { ListChecks } from '@phosphor-icons/react';
import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Badge } from '../../ui/Badge';
import { Button } from '../../ui/Button';
import { BoardDto, fetchBoard, fetchProjectBoards } from '../boards/api/boardsClient';
import {
  TaskPlanDto,
  TaskPlanRequestError,
  applyTaskPlan,
  dismissTaskPlan,
  editTaskPlanEntry,
  generateTaskPlan,
  isBlockedPlanApply,
  listTaskPlans,
} from './api/taskPlanClient';

interface TaskPlanPanelProps {
  projectId: string;
  ideaId: string;
  /** Only a current specification can generate a plan (031 FR-001). */
  hasCurrentSpecification: boolean;
}

/** The AI-proposed task plan for an Idea's current Specification (feature 031, ADR 0013).
 *
 *  The plan is inert: every task below is created only by the human apply, which is
 *  policy-gated (013) and atomic. Undecided is never accepted implicitly — entries are
 *  kept unless the reviewer removes them, and nothing exists until Apply. */
export function TaskPlanPanel({ projectId, ideaId, hasCurrentSpecification }: TaskPlanPanelProps) {
  const { t } = useLocaleContext();
  const [plans, setPlans] = useState<TaskPlanDto[]>([]);
  const [boards, setBoards] = useState<{ id: string; name: string }[]>([]);
  const [board, setBoard] = useState<BoardDto | null>(null);
  const [columnId, setColumnId] = useState('');
  const [editingEntryId, setEditingEntryId] = useState<string | null>(null);
  const [entryTitle, setEntryTitle] = useState('');
  const [pendingApproval, setPendingApproval] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function reload() {
    const raw = await listTaskPlans(projectId, ideaId).catch(() => []);
    setPlans(Array.isArray(raw) ? raw : []);
  }

  useEffect(() => {
    void reload();
    fetchProjectBoards(projectId)
      .then((list) => setBoards(Array.isArray(list) ? list : []))
      .catch(() => setBoards([]));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [projectId, ideaId]);

  const current = plans.find((p) => p.status === 'proposed') ?? plans[0] ?? null;
  const isProposed = current?.status === 'proposed';

  function errorMessage(code: string): string {
    switch (code) {
      case 'no_current_specification':
        return t.taskPlanErrorNoSpec;
      case 'plan_generation_running':
        return t.taskPlanErrorRunning;
      case 'no_model_configured':
        return t.taskPlanErrorNoModel;
      case 'invalid_model_output':
      case 'provider_call_failed':
        return t.taskPlanErrorProvider;
      case 'invalid_target':
        return t.taskPlanErrorInvalidTarget;
      case 'plan_not_proposed':
        return t.taskPlanErrorNotProposed;
      default:
        return t.taskPlanErrorGeneric;
    }
  }

  async function run(action: () => Promise<void>) {
    setBusy(true);
    setError(null);
    try {
      await action();
    } catch (cause) {
      setError(cause instanceof TaskPlanRequestError ? errorMessage(cause.code) : t.taskPlanErrorGeneric);
    } finally {
      setBusy(false);
    }
  }

  async function selectBoard(boardId: string) {
    if (!boardId) {
      setBoard(null);
      setColumnId('');
      return;
    }
    const detail = await fetchBoard(boardId).catch(() => null);
    setBoard(detail);
    setColumnId(detail?.columns[0]?.id ?? '');
  }

  return (
    <section className="task-plan-panel" aria-label={t.taskPlanPanelLabel}>
      <header className="task-plan-panel-header">
        <h2>
          <ListChecks size={18} weight="regular" aria-hidden="true" /> {t.taskPlanPanelTitle}
        </h2>
        <Button
          variant="tertiary"
          onClick={() => void run(async () => {
            await generateTaskPlan(projectId, ideaId);
            await reload();
          })}
          loading={busy}
          disabled={!hasCurrentSpecification}
        >
          {t.taskPlanGenerateButton}
        </Button>
      </header>
      {!hasCurrentSpecification && plans.length === 0 && (
        <p className="task-plan-hint">{t.taskPlanNeedsSpec}</p>
      )}
      {error && <p role="alert">{error}</p>}
      {pendingApproval && (
        <p role="status" className="task-plan-approval-pending">{t.taskPlanApprovalPending}</p>
      )}

      {current && current.status !== 'failed' && (
        <div className="task-plan">
          <header>
            <Badge variant={current.status === 'applied' ? 'success' : current.status === 'proposed' ? 'info' : 'neutral'}>
              {current.status === 'applied'
                ? t.taskPlanStatusApplied
                : current.status === 'proposed'
                  ? t.taskPlanStatusProposed
                  : current.status === 'superseded'
                    ? t.taskPlanStatusSuperseded
                    : t.taskPlanStatusDismissed}
            </Badge>
          </header>
          <ul className="task-plan-entries">
            {current.entries.map((entry) => (
              <li key={entry.id} data-removed={entry.removed}>
                {editingEntryId === entry.id ? (
                  <form
                    onSubmit={(event) => {
                      event.preventDefault();
                      void run(async () => {
                        await editTaskPlanEntry(projectId, current.id, entry.id, { title: entryTitle.trim() });
                        setEditingEntryId(null);
                        await reload();
                      });
                    }}
                  >
                    <label className="visually-hidden" htmlFor={`plan-entry-${entry.id}`}>
                      {t.taskPlanEntryTitleLabel}
                    </label>
                    <input
                      id={`plan-entry-${entry.id}`}
                      value={entryTitle}
                      onChange={(event) => setEntryTitle(event.target.value)}
                      maxLength={140}
                    />
                    <Button type="submit" disabled={busy}>{t.taskPlanEntrySave}</Button>
                    <Button type="button" variant="secondary" onClick={() => setEditingEntryId(null)}>
                      {t.taskPlanEntryCancel}
                    </Button>
                  </form>
                ) : (
                  <>
                    <strong>{entry.title}</strong>
                    {entry.priority && <Badge variant="neutral">{entry.priority}</Badge>}
                    {entry.removed && <Badge variant="neutral">{t.taskPlanEntryRemoved}</Badge>}
                    {entry.created_task_id && <Badge variant="success">{t.taskPlanEntryCreated}</Badge>}
                    <p>{entry.description}</p>
                    {isProposed && !entry.removed && (
                      <span className="task-plan-entry-actions">
                        <Button
                          variant="tertiary"
                          onClick={() => {
                            setEditingEntryId(entry.id);
                            setEntryTitle(entry.title);
                          }}
                        >
                          {t.taskPlanEntryEdit}
                        </Button>
                        <Button
                          variant="tertiary"
                          onClick={() => void run(async () => {
                            await editTaskPlanEntry(projectId, current.id, entry.id, { removed: true });
                            await reload();
                          })}
                        >
                          {t.taskPlanEntryRemove}
                        </Button>
                      </span>
                    )}
                  </>
                )}
              </li>
            ))}
          </ul>

          {isProposed && (
            <footer className="task-plan-actions">
              <label>
                {t.taskPlanBoardLabel}
                <select value={board?.id ?? ''} onChange={(event) => void selectBoard(event.target.value)}>
                  <option value="">{t.taskPlanBoardPlaceholder}</option>
                  {boards.map((b) => (
                    <option key={b.id} value={b.id}>{b.name}</option>
                  ))}
                </select>
              </label>
              {board && (
                <label>
                  {t.taskPlanColumnLabel}
                  <select value={columnId} onChange={(event) => setColumnId(event.target.value)}>
                    {board.columns.map((c) => (
                      <option key={c.id} value={c.id}>{c.name}</option>
                    ))}
                  </select>
                </label>
              )}
              <Button
                onClick={() => void run(async () => {
                  if (!board || !columnId) {
                    setError(t.taskPlanErrorPickTarget);
                    return;
                  }
                  const result = await applyTaskPlan(projectId, current.id, board.id, columnId);
                  if (isBlockedPlanApply(result)) {
                    setPendingApproval(true);
                    return;
                  }
                  setPendingApproval(false);
                  await reload();
                })}
                loading={busy}
                disabled={!board || !columnId}
              >
                {t.taskPlanApply}
              </Button>
              <Button
                variant="danger"
                onClick={() => void run(async () => {
                  await dismissTaskPlan(projectId, current.id);
                  await reload();
                })}
                disabled={busy}
              >
                {t.taskPlanDismiss}
              </Button>
            </footer>
          )}
        </div>
      )}
    </section>
  );
}
