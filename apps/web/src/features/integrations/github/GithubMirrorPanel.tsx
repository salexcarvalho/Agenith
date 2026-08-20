import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../../i18n/LocaleProvider';
import { fetchMirror, type MirrorRefDto } from './api/githubClient';

/** Feature 033 — read-only mirror of GitHub state for a linked task (ADR-0014: pure
 * reflection; divergence is resolved by moving the task, never by the panel). */
export function GithubMirrorPanel({ taskId }: { taskId: string }) {
  const { t } = useLocaleContext();
  const [refs, setRefs] = useState<MirrorRefDto[] | null>(null);

  useEffect(() => {
    fetchMirror(taskId).then(setRefs).catch(() => setRefs(null));
  }, [taskId]);

  if (!refs || refs.length === 0) return null;

  return (
    <section className="github-mirror">
      <h2>{t.githubMirrorTitle}</h2>
      {refs.map((ref) => (
        <div className="github-mirror-ref" key={ref.external_id}>
          <p>
            {ref.external_url
              ? <a href={ref.external_url} target="_blank" rel="noreferrer">#{ref.external_id}</a>
              : <span>#{ref.external_id}</span>}{' '}
            <span className={`github-mirror-state github-mirror-state-${ref.issue_state ?? 'unknown'}`}>
              {ref.issue_state === 'closed' ? t.githubMirrorStateClosed : t.githubMirrorStateOpen}
            </span>
            {ref.diverged && (
              <strong className="github-mirror-diverged" role="status"> {t.githubMirrorDiverged}</strong>
            )}
          </p>
          {ref.diverged && <p className="github-mirror-diverged-hint">{t.githubMirrorDivergedHint}</p>}
          {ref.items.length > 0 && (
            <ul className="github-mirror-items">
              {ref.items.map((item) => (
                <li key={`${item.kind}-${item.identifier}`}>
                  <span>{item.kind === 'pr' ? t.githubMirrorItemPr : item.kind === 'commit' ? t.githubMirrorItemCommit : t.githubMirrorItemCheck}</span>{' '}
                  {item.url
                    ? <a href={item.url} target="_blank" rel="noreferrer">{item.kind === 'commit' ? item.identifier.slice(0, 7) : `#${item.identifier}`}</a>
                    : <span>{item.kind === 'commit' ? item.identifier.slice(0, 7) : item.identifier}</span>}
                  {item.state && <span className="github-mirror-item-state"> — {item.state}</span>}
                </li>
              ))}
            </ul>
          )}
        </div>
      ))}
    </section>
  );
}
