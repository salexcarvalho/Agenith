import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { fetchProjectIdeas, type IdeaListItemDto } from './api/ideasClient';

export function IdeasList() {
  const { t } = useLocaleContext();
  const { status, current } = useTenancyContext();
  const [ideas, setIdeas] = useState<IdeaListItemDto[]>([]);

  useEffect(() => {
    if (status === 'ready' && current) {
      fetchProjectIdeas(current.id).then(setIdeas);
    }
  }, [status, current]);

  if (status !== 'ready' || !current) {
    return (
      <section className="ideas-list">
        <h1>{t.ideasListTitle}</h1>
        <p className="state-empty">{t.shellNoProjectContext}</p>
      </section>
    );
  }

  return (
    <section className="ideas-list">
      <h1>{t.ideasListTitle}</h1>
      {ideas.length === 0 ? (
        <p className="state-empty">{t.ideasListEmpty}</p>
      ) : (
        <ul>
          {ideas.map((idea) => (
            <li key={idea.id}>
              <Link to={`/ideas/${idea.id}`}>{idea.title}</Link>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
