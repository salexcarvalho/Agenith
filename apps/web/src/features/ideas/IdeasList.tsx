import { Lightbulb } from '@phosphor-icons/react';
import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { Badge, type BadgeVariant } from '../../ui/Badge';
import { EmptyState } from '../../ui/EmptyState';
import { PageHeader } from '../../ui/PageHeader';
import { fetchProjectIdeas, type IdeaListItemDto } from './api/ideasClient';

const STATE_BADGE_VARIANT: Record<string, BadgeVariant> = {
  DRAFT: 'neutral',
  PROPOSED: 'neutral',
  IN_REVIEW: 'warning',
  APPROVED: 'info',
  PLANNED: 'info',
  IN_EXECUTION: 'info',
  DONE: 'success',
  REJECTED: 'error',
  ARCHIVED: 'error',
};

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
        <PageHeader icon={Lightbulb} title={t.ideasListTitle} />
        <p className="state-empty">{t.shellNoProjectContext}</p>
      </section>
    );
  }

  return (
    <section className="ideas-list">
      <PageHeader icon={Lightbulb} title={t.ideasListTitle} />
      {ideas.length === 0 ? (
        <EmptyState icon={Lightbulb} message={t.ideasListEmpty} />
      ) : (
        <div className="ds-table-wrap">
          <table className="ds-table">
            <thead>
              <tr>
                <th>{t.ideasListTitle}</th>
                <th>{t.ideasListStateColumn}</th>
                <th>{t.ideasListTagsColumn}</th>
              </tr>
            </thead>
            <tbody>
              {ideas.map((idea) => (
                <tr key={idea.id}>
                  <td>
                    <Link to={`/ideas/${idea.id}`}>{idea.title}</Link>
                  </td>
                  <td>
                    <Badge variant={STATE_BADGE_VARIANT[idea.state] ?? 'neutral'}>{idea.state}</Badge>
                  </td>
                  <td>{idea.tags.length > 0 ? idea.tags.join(', ') : t.ideasListNoTags}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
