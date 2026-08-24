import { type FormEvent, useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { fetchProfile } from '../settings/api/settingsClient';
import { addChecklistItem, addTaskComment, addTaskDependency, deleteTaskComment, fetchChecklist, fetchComments, fetchDependencies, fetchTask, fetchTaskActivity, updateChecklistItem, updateTask, updateTaskComment, updateTaskSchedule, type ActivityEventDto, type ChecklistItemDto, type CommentDto, type DependencyDto } from './api/tasksClient';
import type { TaskDto } from '../boards/api/boardsClient';
import { Button } from '../../ui/Button';
import { IssueDraftReview } from '../integrations/github/IssueDraftReview';
import { IssueStatusBadge } from '../integrations/github/IssueStatusBadge';
import { GithubMirrorPanel } from '../integrations/github/GithubMirrorPanel';

export function TaskDetail() {
  const { taskId } = useParams<{ taskId: string }>();
  const { t } = useLocaleContext();
  const [task, setTask] = useState<TaskDto | null>(null);
  const [checklist, setChecklist] = useState<ChecklistItemDto[]>([]);
  const [comments, setComments] = useState<CommentDto[]>([]);
  const [dependencies, setDependencies] = useState<DependencyDto[]>([]);
  const [activity, setActivity] = useState<ActivityEventDto[]>([]);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [newChecklist, setNewChecklist] = useState('');
  const [newComment, setNewComment] = useState('');
  const [blockedTaskId, setBlockedTaskId] = useState('');
  const [error, setError] = useState<string | null>(null);
  const [currentUserId, setCurrentUserId] = useState<string | null>(null);
  const [editingComment, setEditingComment] = useState<CommentDto | null>(null);
  const [editCommentBody, setEditCommentBody] = useState('');
  const [startDate, setStartDate] = useState('');
  const [dueDate, setDueDate] = useState('');
  const [estimateDays, setEstimateDays] = useState('');
  const [milestone, setMilestone] = useState(false);
  const [progress, setProgress] = useState('0');
  const [scheduleError, setScheduleError] = useState<string | null>(null);

  useEffect(() => {
    fetchProfile().then((p) => setCurrentUserId(p.id)).catch(() => setCurrentUserId(null));
  }, []);

  const reload = useCallback(async () => {
    if (!taskId) return;
    setError(null);
    try {
      const [taskData, checklistData, commentsData, dependenciesData, activityData] = await Promise.all([
        fetchTask(taskId), fetchChecklist(taskId), fetchComments(taskId), fetchDependencies(taskId), fetchTaskActivity(taskId),
      ]);
      setTask(taskData); setTitle(taskData.title); setDescription(taskData.description ?? '');
      setStartDate(taskData.start_date ?? ''); setDueDate(taskData.due_date ?? '');
      setEstimateDays(taskData.estimate_days != null ? String(taskData.estimate_days) : '');
      setMilestone(taskData.milestone ?? false); setProgress(String(taskData.progress ?? 0));
      setChecklist(checklistData); setComments(commentsData); setDependencies(dependenciesData); setActivity(activityData);
    } catch { setError(t.taskDetailLoadError); }
  }, [taskId, t.taskDetailLoadError]);

  useEffect(() => { void reload(); }, [reload]);

  async function mutate(action: () => Promise<unknown>, clear?: () => void) {
    setError(null);
    try { await action(); clear?.(); await reload(); } catch { setError(t.taskDetailMutationError); }
  }

  if (!task && !error) return <section className="task-detail"><p className="state-loading" role="status">{t.taskDetailLoading}</p></section>;
  if (!task) return <section className="task-detail"><h1>{t.taskDetailTitle}</h1><p role="alert">{error}</p></section>;

  return <section className="task-detail">
    <Link to={`/boards/${task.board_id}`}>{t.taskBackToBoard}</Link>
    <h1>{task.title}</h1>
    {task.branch_suggestion && (
      <p className="task-branch-suggestion">
        {t.taskBranchSuggestionLabel}: <code>{task.branch_suggestion}</code>{' '}
        <Button variant="secondary" onClick={() => { navigator.clipboard?.writeText(task.branch_suggestion ?? ''); }}>
          {t.taskBranchSuggestionCopy}
        </Button>
      </p>
    )}
    {error && <p role="alert">{error}</p>}
    <div className="task-detail-grid">
      <section className="ds-card">
        <h2>{t.taskDetailsSection}</h2>
        <form onSubmit={(event: FormEvent) => { event.preventDefault(); mutate(() => updateTask(task.id, { title, description: description || null, priority: task.priority, due_date: task.due_date, labels: task.labels })); }}>
          <label>{t.taskTitleLabel}<input value={title} onChange={(event) => setTitle(event.target.value)} required /></label>
          <label>{t.taskDescriptionLabel}<textarea value={description} onChange={(event) => setDescription(event.target.value)} rows={5} /></label>
          <Button type="submit">{t.settingsSave}</Button>
        </form>
      </section>
      <section className="ds-card task-schedule">
        <h2>{t.taskScheduleSection}</h2>
        <form onSubmit={(event: FormEvent) => {
          event.preventDefault();
          setScheduleError(null);
          updateTaskSchedule(task.id, {
            start_date: startDate || null,
            due_date: dueDate || null,
            estimate_days: estimateDays === '' ? null : Number(estimateDays),
            milestone,
            progress: Number(progress) || 0,
          }).then(reload).catch(() => setScheduleError(t.taskScheduleError));
        }}>
          <label>{t.taskStartDateLabel}<input type="date" value={startDate} onChange={(e) => setStartDate(e.target.value)} /></label>
          <label>{t.taskDueDateLabel}<input type="date" value={dueDate} onChange={(e) => setDueDate(e.target.value)} /></label>
          <label>{t.taskEstimateLabel}<input type="number" min="0.5" step="0.5" value={estimateDays} onChange={(e) => setEstimateDays(e.target.value)} /></label>
          <label><input type="checkbox" checked={milestone} onChange={(e) => setMilestone(e.target.checked)} /> {t.taskMilestoneLabel}</label>
          <label>{t.taskProgressLabel}<input type="number" min="0" max="100" value={progress} onChange={(e) => setProgress(e.target.value)} /></label>
          <Button type="submit">{t.taskScheduleSave}</Button>
        </form>
        {scheduleError && <p role="alert">{scheduleError}</p>}
      </section>
      <section className="ds-card"><h2>{t.taskChecklistTitle}</h2>
        {checklist.length === 0 ? <p className="state-empty">{t.taskChecklistEmpty}</p> : <ul>{checklist.map((item) => <li key={item.id}><label><input type="checkbox" checked={item.completed} onChange={(event) => mutate(() => updateChecklistItem(task.id, item.id, event.target.checked))} />{item.text}</label></li>)}</ul>}
        <form onSubmit={(event) => { event.preventDefault(); mutate(() => addChecklistItem(task.id, newChecklist), () => setNewChecklist('')); }}><label>{t.taskChecklistNew}<input value={newChecklist} onChange={(event) => setNewChecklist(event.target.value)} required /></label><Button type="submit">{t.taskChecklistAdd}</Button></form>
      </section>
      <section className="ds-card"><h2>{t.taskCommentsTitle}</h2>
        {comments.length === 0 ? <p className="state-empty">{t.taskCommentsEmpty}</p> : <ul>{comments.filter((comment) => !comment.deleted_at).map((comment) => <li key={comment.id}>
          {comment.body}
          {comment.edited_at && <em> ({t.commentEditedIndicator})</em>}
          {comment.author_user_id === currentUserId && (
            <>
              <Button variant="secondary" onClick={() => { setEditingComment(comment); setEditCommentBody(comment.body); }}>{t.commentEditAction}</Button>
              <Button variant="secondary" onClick={() => mutate(() => deleteTaskComment(task.id, comment.id))}>{t.commentDeleteAction}</Button>
            </>
          )}
        </li>)}</ul>}
        <form onSubmit={(event) => { event.preventDefault(); mutate(() => addTaskComment(task.id, newComment), () => setNewComment('')); }}><label>{t.taskCommentNew}<textarea value={newComment} onChange={(event) => setNewComment(event.target.value)} required /></label><Button type="submit">{t.taskCommentAdd}</Button></form>
      </section>
      {editingComment && (
        <div className="ds-dialog-backdrop">
          <section className="ds-dialog" role="dialog" aria-modal="true" aria-labelledby="task-comment-edit-title">
            <h2 id="task-comment-edit-title">{t.commentEditAction}</h2>
            <label>
              {t.commentEditBodyLabel}
              <textarea value={editCommentBody} onChange={(e) => setEditCommentBody(e.target.value)} />
            </label>
            <div className="ds-dialog-actions">
              <Button variant="secondary" onClick={() => setEditingComment(null)}>{t.cancel}</Button>
              <Button onClick={() => mutate(() => updateTaskComment(task.id, editingComment.id, editCommentBody), () => setEditingComment(null))}>
                {t.save}
              </Button>
            </div>
          </section>
        </div>
      )}
      <section className="ds-card"><h2>{t.taskDependenciesTitle}</h2>
        {dependencies.length === 0 ? <p className="state-empty">{t.taskDependenciesEmpty}</p> : <ul>{dependencies.map((dependency) => <li key={dependency.id}>{dependency.blocking_task_id} → {dependency.blocked_task_id}</li>)}</ul>}
        <form onSubmit={(event) => { event.preventDefault(); mutate(() => addTaskDependency(task.id, blockedTaskId), () => setBlockedTaskId('')); }}><label>{t.taskBlockedTaskId}<input value={blockedTaskId} onChange={(event) => setBlockedTaskId(event.target.value)} required /></label><Button type="submit">{t.taskDependencyAdd}</Button></form>
      </section>
      <section className="ds-card"><h2>{t.taskActivityTitle}</h2>{activity.length === 0 ? <p className="state-empty">{t.taskActivityEmpty}</p> : <ul>{activity.map((event, index) => <li key={`${event.timestamp}-${index}`}>{event.type}</li>)}</ul>}</section>
      <section className="ds-card task-github"><IssueStatusBadge taskId={task.id} /><GithubMirrorPanel taskId={task.id} /><IssueDraftReview taskId={task.id} onSubmitted={reload} /></section>
    </div>
  </section>;
}
