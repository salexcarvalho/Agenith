import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../../i18n/LocaleProvider';
import { Button } from '../../../ui/Button';
import { fetchProjectBoards, fetchBoard, type ColumnDto } from '../../boards/api/boardsClient';
import { fetchSyncSettings, updateSyncSettings } from './api/githubClient';

/** Feature 033 US3 — opt-in auto-move on issue close (ADR-0014 §3: default OFF; the move is
 * an INTERNAL_WRITE under the project's approval policy, never a webhook side door). */
export function SyncSettingsPanel({ projectId }: { projectId: string }) {
  const { t } = useLocaleContext();
  const [enabled, setEnabled] = useState(false);
  const [targetColumnId, setTargetColumnId] = useState('');
  const [columns, setColumns] = useState<ColumnDto[]>([]);
  const [status, setStatus] = useState<'idle' | 'saved' | 'error'>('idle');

  useEffect(() => {
    fetchSyncSettings(projectId)
      .then((settings) => {
        setEnabled(settings.auto_move_on_issue_close);
        setTargetColumnId(settings.target_column_id ?? '');
      })
      .catch(() => undefined);
    fetchProjectBoards(projectId)
      .then(async (boards) => {
        const detailed = await Promise.all(boards.map((board) => fetchBoard(board.id)));
        setColumns(detailed.flatMap((board) => board.columns));
      })
      .catch(() => setColumns([]));
  }, [projectId]);

  const handleSave = async () => {
    setStatus('idle');
    try {
      const saved = await updateSyncSettings(projectId, {
        auto_move_on_issue_close: enabled,
        target_column_id: enabled ? targetColumnId || null : null,
      });
      setEnabled(saved.auto_move_on_issue_close);
      setTargetColumnId(saved.target_column_id ?? '');
      setStatus('saved');
    } catch {
      setStatus('error');
    }
  };

  return (
    <section className="github-sync-settings">
      <h2>{t.githubSyncSettingsTitle}</h2>
      <p className="github-sync-settings-hint">{t.githubSyncSettingsHint}</p>
      <label>
        <input type="checkbox" checked={enabled} onChange={(e) => setEnabled(e.target.checked)} />{' '}
        {t.githubSyncAutoMoveLabel}
      </label>
      {enabled && (
        <label>
          {t.githubSyncTargetColumnLabel}
          <select value={targetColumnId} onChange={(e) => setTargetColumnId(e.target.value)}>
            <option value="">—</option>
            {columns.map((column) => (
              <option key={column.id} value={column.id}>{column.name}</option>
            ))}
          </select>
        </label>
      )}
      <Button onClick={handleSave}>{t.githubSyncSettingsSave}</Button>
      {status === 'saved' && <p role="status">{t.githubSyncSettingsSaved}</p>}
      {status === 'error' && <p role="alert">{t.githubSyncSettingsError}</p>}
    </section>
  );
}
