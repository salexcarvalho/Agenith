import { useEffect, useState, type FormEvent } from 'react';
import { Link, useParams } from 'react-router';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import {
  addIdeaComment,
  fetchIdea,
  fetchIdeaActivity,
  type ActivityEventDto,
  type IdeaDto,
} from './api/ideasClient';

export function IdeaDetail() {
  const { t } = useLocaleContext();
  const { ideaId } = useParams<{ ideaId: string }>();
  const [idea, setIdea] = useState<IdeaDto | null>(null);
  const [activity, setActivity] = useState<ActivityEventDto[]>([]);
  const [commentBody, setCommentBody] = useState('');

  async function reload() {
    if (!ideaId) return;
    const [ideaData, activityData] = await Promise.all([
      fetchIdea(ideaId),
      fetchIdeaActivity(ideaId),
    ]);
    setIdea(ideaData);
    setActivity(activityData);
  }

  useEffect(() => {
    reload();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ideaId]);

  async function handleSubmitComment(event: FormEvent) {
    event.preventDefault();
    if (!ideaId || commentBody.trim().length === 0) return;
    await addIdeaComment(ideaId, commentBody);
    setCommentBody('');
    await reload();
  }

  if (!idea) {
    return (
      <section className="idea-detail">
        <p>{t.shellLoadingContext}</p>
      </section>
    );
  }

  return (
    <section className="idea-detail">
      <Link to="/ideas">{t.ideaBackToList}</Link>
      <h1>{idea.title}</h1>
      <p className="idea-detail-state">
        {t.ideaStateLabel}: {idea.state}
      </p>
      <p>{idea.description || t.ideaDescriptionEmpty}</p>
      {idea.tags.length > 0 && (
        <p className="idea-detail-tags">
          {t.ideaTagsLabel}: {idea.tags.join(', ')}
        </p>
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
    </section>
  );
}
