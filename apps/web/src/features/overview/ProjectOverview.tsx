import { SquaresFour } from '@phosphor-icons/react';
import { useEffect, useState } from 'react';
import { Link } from 'react-router';
import { fetchProjectBoards } from '../boards/api/boardsClient';
import { fetchProjectTasks } from '../tasks/api/tasksClient';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { PageHeader } from '../../ui/PageHeader';

interface OverviewSummary {
  boards: number;
  tasks: number;
}

export function ProjectOverview() {
  const { t } = useLocaleContext();
  const { status, current } = useTenancyContext();
  const [summary, setSummary] = useState<OverviewSummary | null>(null);
  const [error, setError] = useState(false);

  useEffect(() => {
    if (status !== 'ready' || !current) return;
    setError(false);
    Promise.all([fetchProjectBoards(current.id), fetchProjectTasks(current.id)])
      .then(([boards, tasks]) => setSummary({ boards: boards.length, tasks: tasks.length }))
      .catch(() => setError(true));
  }, [status, current]);

  if (status !== 'ready' || !current) {
    return <section className="project-overview"><PageHeader icon={SquaresFour} title={t.navOverview} /><p className="state-empty">{t.shellNoProjectContext}</p></section>;
  }

  return (
    <section className="project-overview">
      <PageHeader icon={SquaresFour} title={t.overviewTitle} description={t.overviewIntro} />
      {error && <p role="alert">{t.errorGeneric}</p>}
      {!summary && !error ? (
        <p className="state-loading" role="status">{t.overviewLoading}</p>
      ) : summary ? (
        <div className="overview-grid">
          <Link className="ds-card overview-stat" to="/boards">
            <strong>{summary.boards}</strong><span>{t.overviewBoardsLabel}</span>
          </Link>
          <Link className="ds-card overview-stat" to="/tasks">
            <strong>{summary.tasks}</strong><span>{t.overviewTasksLabel}</span>
          </Link>
          <Link className="ds-card overview-action" to="/boards">{t.overviewManageWork}</Link>
          <Link className="ds-card overview-action" to="/brainstorm">{t.overviewOpenBrainstorm}</Link>
        </div>
      ) : null}
    </section>
  );
}
