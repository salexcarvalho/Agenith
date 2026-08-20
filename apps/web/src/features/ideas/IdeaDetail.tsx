import { useEffect, useState, type FormEvent } from 'react';
import { Link, useParams } from 'react-router';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { SpecificationPanel } from './SpecificationPanel';
import { TaskPlanPanel } from './TaskPlanPanel';
import { fetchProfile } from '../settings/api/settingsClient';
import {
  addIdeaComment,
  commentsFromActivity,
  deleteIdeaComment,
  fetchIdea,
  fetchIdeaActivity,
  IDEA_STATE_TRANSITIONS,
  transitionIdea,
  updateIdea,
  updateIdeaComment,
  type ActivityEventDto,
  type IdeaCommentDto,
  type IdeaDto,
} from './api/ideasClient';

export function IdeaDetail() {
  const { t } = useLocaleContext();
  const { ideaId } = useParams<{ ideaId: string }>();
  const [idea, setIdea] = useState<IdeaDto | null>(null);
  const [activity, setActivity] = useState<ActivityEventDto[]>([]);
  const [commentBody, setCommentBody] = useState('');
  const [currentUserId, setCurrentUserId] = useState<string | null>(null);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [tags, setTags] = useState('');
  const [nextState, setNextState] = useState('');
  const [editingComment, setEditingComment] = useState<IdeaCommentDto | null>(null);
  const [editCommentBody, setEditCommentBody] = useState('');
  const [error, setError] = useState<string | null>(null);

  async function reload() {
    if (!ideaId) return;
    const [ideaData, activityData] = await Promise.all([
      fetchIdea(ideaId),
      fetchIdeaActivity(ideaId),
    ]);
    setIdea(ideaData);
    setTitle(ideaData.title);
    setDescription(ideaData.description ?? '');
    setTags(ideaData.tags.join(', '));
    setActivity(activityData);
  }

  useEffect(() => {
    reload();
    fetchProfile().then((p) => setCurrentUserId(p.id)).catch(() => setCurrentUserId(null));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ideaId]);

  async function mutate(action: () => Promise<unknown>, clear?: () => void) {
    setError(null);
    try {
      await action();
      clear?.();
      await reload();
    } catch {
      setError(t.errorGeneric);
    }
  }

  async function handleSubmitComment(event: FormEvent) {
    event.preventDefault();
    if (!ideaId || commentBody.trim().length === 0) return;
    await mutate(() => addIdeaComment(ideaId, commentBody), () => setCommentBody(''));
  }

  async function handleSaveIdea(event: FormEvent) {
    event.preventDefault();
    if (!ideaId) return;
    await mutate(() =>
      updateIdea(ideaId, {
        title,
        description: description.trim() === '' ? null : description,
        tags: tags.split(',').map((tag) => tag.trim()).filter(Boolean),
      }),
    );
  }

  async function handleTransition(event: FormEvent) {
    event.preventDefault();
    if (!ideaId || !nextState) return;
    await mutate(() => transitionIdea(ideaId, nextState), () => setNextState(''));
  }

  if (!idea) {
    return (
      <section className="idea-detail">
        <p>{t.shellLoadingContext}</p>
      </section>
    );
  }

  const comments = commentsFromActivity(activity).filter((c) => !c.deleted_at);
  const validNextStates = IDEA_STATE_TRANSITIONS[idea.state] ?? [];

  return (
    <section className="idea-detail">
      <Link to="/ideas">{t.ideaBackToList}</Link>
      <h1>{idea.title}</h1>
      {error && <p role="alert">{error}</p>}
      <p className="idea-detail-state">
        {t.ideaStateLabel}: {idea.state}
      </p>

      <form onSubmit={handleSaveIdea} className="ds-card">
        <label>{t.ideaTitleLabel}<input value={title} onChange={(e) => setTitle(e.target.value)} required /></label>
        <label>{t.ideaDescriptionLabelEdit}<textarea value={description} onChange={(e) => setDescription(e.target.value)} rows={4} /></label>
        <label>{t.ideaTagsLabel}<input value={tags} onChange={(e) => setTags(e.target.value)} /></label>
        <Button type="submit">{t.settingsSave}</Button>
      </form>

      {validNextStates.length > 0 && (
        <form onSubmit={handleTransition} className="ds-card">
          <label>
            {t.ideaTransitionLabel}
            <select value={nextState} onChange={(e) => setNextState(e.target.value)}>
              <option value="">{t.ideaTransitionSelect}</option>
              {validNextStates.map((s) => <option key={s} value={s}>{s}</option>)}
            </select>
          </label>
          <Button type="submit" disabled={!nextState}>{t.ideaTransitionSubmit}</Button>
        </form>
      )}

      <h2>{t.ideaActivityTitle}</h2>
      {activity.length === 0 ? (
        <p>{t.ideaActivityEmpty}</p>
      ) : (
        <ul className="idea-activity-list">
          {activity.map((event, index) => (
            <li key={index}>
              {event.type === 'created' && t.ideaActivityCreated}
              {event.type === 'transition' && t.ideaActivityTransition}
              {event.type === 'comment' && (
                <>
                  {t.ideaActivityComment}: {String(event.data.body ?? '')}
                </>
              )}
            </li>
          ))}
        </ul>
      )}

      <h2>{t.taskCommentsTitle}</h2>
      {comments.length === 0 ? <p className="state-empty">{t.ideaCommentsEmpty}</p> : (
        <ul>
          {comments.map((comment) => (
            <li key={comment.id}>
              {comment.body}
              {comment.edited_at && <em> ({t.commentEditedIndicator})</em>}
              {comment.author_user_id === currentUserId && (
                <>
                  <Button variant="secondary" onClick={() => { setEditingComment(comment); setEditCommentBody(comment.body); }}>{t.commentEditAction}</Button>
                  <Button variant="secondary" onClick={() => mutate(() => deleteIdeaComment(idea.id, comment.id))}>{t.commentDeleteAction}</Button>
                </>
              )}
            </li>
          ))}
        </ul>
      )}

      <form onSubmit={handleSubmitComment}>
        <label htmlFor="idea-comment-input">{t.ideaCommentPlaceholder}</label>
        <input
          id="idea-comment-input"
          type="text"
          value={commentBody}
          onChange={(event) => setCommentBody(event.target.value)}
          placeholder={t.ideaCommentPlaceholder}
        />
        <Button type="submit">{t.ideaCommentSubmit}</Button>
      </form>

      {editingComment && (
        <div className="ds-dialog-backdrop">
          <section className="ds-dialog" role="dialog" aria-modal="true" aria-labelledby="idea-comment-edit-title">
            <h2 id="idea-comment-edit-title">{t.commentEditAction}</h2>
            <label>
              {t.commentEditBodyLabel}
              <textarea value={editCommentBody} onChange={(e) => setEditCommentBody(e.target.value)} />
            </label>
            <div className="ds-dialog-actions">
              <Button variant="secondary" onClick={() => setEditingComment(null)}>{t.cancel}</Button>
              <Button onClick={() => mutate(() => updateIdeaComment(idea.id, editingComment.id, editCommentBody), () => setEditingComment(null))}>
                {t.save}
              </Button>
            </div>
          </section>
        </div>
      )}
      {idea && (
        <SpecificationPanel
          projectId={idea.project_id}
          ideaId={idea.id}
          ideaState={idea.state}
          onIdeaChanged={() => void reload()}
        />
      )}
      {idea && (
        <TaskPlanPanel
          projectId={idea.project_id}
          ideaId={idea.id}
          // A current Specification exists exactly when spec approval moved the idea to
          // PLANNED (or work already started from it).
          hasCurrentSpecification={['PLANNED', 'IN_EXECUTION', 'DONE'].includes(idea.state)}
        />
      )}
    </section>
  );
}
