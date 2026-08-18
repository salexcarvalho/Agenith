import { Lightbulb } from '@phosphor-icons/react';
import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { Badge, type BadgeVariant } from '../../ui/Badge';
import type { Column } from '../../ui/DataTable';
import { ListPage } from '../../ui/ListPage';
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
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (status !== 'ready' || !current) return;
    setLoading(true);
    fetchProjectIdeas(current.id)
      .then(setIdeas)
      .catch(() => setError(t.errorGeneric))
      .finally(() => setLoading(false));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [status, current]);

  const columns: Column<IdeaListItemDto>[] = [
    {
      key: 'title',
      header: t.ideasListTitle,
      render: (idea) => <Link to={`/ideas/${idea.id}`}>{idea.title}</Link>,
    },
    {
      key: 'state',
      header: t.ideasListStateColumn,
      render: (idea) => (
        <Badge variant={STATE_BADGE_VARIANT[idea.state] ?? 'neutral'}>{idea.state}</Badge>
      ),
    },
    {
      key: 'tags',
      header: t.ideasListTagsColumn,
      render: (idea) => (idea.tags.length > 0 ? idea.tags.join(', ') : t.ideasListNoTags),
    },
  ];

  return (
    <ListPage
      className="ideas-list"
      icon={Lightbulb}
      title={t.ideasListTitle}
      loading={status === 'loading' || (status === 'ready' && loading)}
      error={error}
      columns={columns}
      rows={ideas}
      rowKey={(idea) => idea.id}
      empty={{
        icon: Lightbulb,
        message: status === 'ready' && current ? t.ideasListEmpty : t.shellNoProjectContext,
      }}
    />
  );
}
