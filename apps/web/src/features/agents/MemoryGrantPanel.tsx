import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { createGrant, GrantDto, listGrants, revokeGrant } from './api/agentsClient';

interface MemoryGrantPanelProps {
  projectId: string;
}

/** Lists a Project's memory access grants (as source or target) and lets a dual-scope
 * administrator create a new one or revoke an existing one (feature 014, FR-006/FR-008). Grant
 * creation authority is enforced server-side — a 403 here just means this actor isn't the
 * Workspace/Organization OWNER governing both Projects; the panel itself doesn't pre-filter. */
export function MemoryGrantPanel({ projectId }: MemoryGrantPanelProps) {
  const { t } = useLocaleContext();
  const [grants, setGrants] = useState<GrantDto[]>([]);
  const [targetProjectId, setTargetProjectId] = useState('');
  const [reason, setReason] = useState('');
  const [error, setError] = useState<string | null>(null);

  const refresh = () => {
    listGrants(projectId).then(setGrants).catch(() => setGrants([]));
  };

  useEffect(refresh, [projectId]);

  const handleCreate = async () => {
    setError(null);
    try {
      await createGrant(projectId, targetProjectId, reason);
      setTargetProjectId('');
      setReason('');
      refresh();
    } catch {
      setError(t.agentsMemoryGrantDenied);
    }
  };

  const handleRevoke = async (grantId: string) => {
    await revokeGrant(grantId);
    refresh();
  };

  return (
    <section className="agents-memory-grants">
      <h2>{t.agentsMemoryGrantsTitle}</h2>

      <div>
        <label>
          {t.agentsMemoryGrantTargetLabel}
          <input value={targetProjectId} onChange={(e) => setTargetProjectId(e.target.value)} />
        </label>
        <label>
          {t.agentsMemoryGrantReasonLabel}
          <input value={reason} onChange={(e) => setReason(e.target.value)} />
        </label>
        <Button variant="primary" onClick={handleCreate}>
          {t.agentsMemoryGrantSubmit}
        </Button>
        {error && <p role="alert">{error}</p>}
      </div>

      {grants.length === 0 ? (
        <p>{t.agentsMemoryNoGrants}</p>
      ) : (
        <ul>
          {grants.map((grant) => (
            <li key={grant.id}>
              <span>{grant.source_project_id}</span> → <span>{grant.target_project_id}</span> ({grant.reason})
              {grant.revoked_at ? (
                <span>{t.agentsMemoryGrantRevoked}</span>
              ) : (
                <Button variant="secondary" onClick={() => handleRevoke(grant.id)}>
                  {t.agentsMemoryGrantRevokeSubmit}
                </Button>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
