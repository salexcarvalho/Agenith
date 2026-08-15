import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import {
  CatalogEntryDto,
  fetchEffectiveCatalog,
  removeWorkspaceOverride,
  setWorkspaceOverride,
  setWorkspaceOverridePermission,
} from './api/aiAdminClient';

interface WorkspaceOverridePanelProps {
  workspaceId: string;
  /** Whether the caller can grant permission (Organization OWNER) — permission grant UI is
   * hidden for a Workspace OWNER/ADMIN who can only narrow once permission already exists. */
  canGrantPermission: boolean;
}

/** Grant/narrow a Workspace's effective catalog — never widens beyond the Organization's state
 * (FR-012). Overrides are applied to entries already visible in the effective catalog; narrowing
 * simply removes an entry from view, restoring re-adds it (no separate "all org entries" list
 * is fetched here, keeping the narrow-only invariant structural on the frontend too). */
export function WorkspaceOverridePanel({ workspaceId, canGrantPermission }: WorkspaceOverridePanelProps) {
  const { t } = useLocaleContext();
  const [entries, setEntries] = useState<CatalogEntryDto[]>([]);
  const [permitted, setPermitted] = useState(false);

  const refresh = () => {
    fetchEffectiveCatalog(workspaceId).then(setEntries).catch(() => setEntries([]));
  };

  useEffect(refresh, [workspaceId]);

  const handleGrantToggle = async () => {
    const result = await setWorkspaceOverridePermission(workspaceId, !permitted);
    setPermitted(result.override_permitted);
  };

  const handleNarrow = async (entryId: string) => {
    await setWorkspaceOverride(workspaceId, entryId);
    refresh();
  };

  const handleRestore = async (entryId: string) => {
    await removeWorkspaceOverride(workspaceId, entryId);
    refresh();
  };

  return (
    <section className="ai-admin-overrides">
      <h2>{t.aiAdminOverridePanelTitle}</h2>

      {canGrantPermission && (
        <label>
          <input type="checkbox" checked={permitted} onChange={handleGrantToggle} />
          {t.aiAdminOverridePermissionLabel}
        </label>
      )}

      {entries.length === 0 ? (
        <p>{t.aiAdminNoEffectiveCatalog}</p>
      ) : (
        <ul>
          {entries.map((entry) => (
            <li key={entry.id}>
              <span>{entry.provider}</span> / <span>{entry.model_id}</span>
              <Button variant="secondary" onClick={() => handleNarrow(entry.id)}>
                {t.aiAdminOverrideNarrowSubmit}
              </Button>
              <Button variant="tertiary" onClick={() => handleRestore(entry.id)}>
                {t.aiAdminOverrideRestoreSubmit}
              </Button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
