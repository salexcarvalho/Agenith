import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../../i18n/LocaleProvider';
import { getIssueStatus, IssueStatusDto } from './api/githubClient';

interface IssueStatusBadgeProps {
  taskId: string;
}

/** Displays a Task's linked GitHub issue status (feature 016, FR-013/FR-014) — always paired
 * with the "Agenith is source of truth" indicator; this is a read-only informational display,
 * never a synchronization mechanism. */
export function IssueStatusBadge({ taskId }: IssueStatusBadgeProps) {
  const { t } = useLocaleContext();
  const [status, setStatus] = useState<IssueStatusDto | null>(null);

  useEffect(() => {
    getIssueStatus(taskId).then(setStatus).catch(() => setStatus(null));
  }, [taskId]);

  if (!status) {
    return <p>{t.githubNoLinkedIssue}</p>;
  }

  return (
    <div className="github-issue-status-badge">
      <a href={status.external_url ?? undefined} target="_blank" rel="noreferrer">
        {t.githubIssueLinkLabel} #{status.external_id}
      </a>
      <p>{t.githubSourceOfTruthNote}</p>
    </div>
  );
}
