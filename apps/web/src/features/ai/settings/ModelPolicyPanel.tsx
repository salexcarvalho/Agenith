import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../../i18n/LocaleProvider';
import { Button } from '../../../ui/Button';
import { CatalogEntryDto, fetchEffectiveCatalog, fetchModelPolicy, updateModelPolicy } from '../api/aiClient';

/** Feature 038 — default/fallback model + per-agent overrides, restricted to admin-enabled
 * effective-catalog entries (product invariant). Fallback is one recorded retry, not routing. */
export function ModelPolicyPanel({ workspaceId }: { workspaceId: string }) {
  const { t } = useLocaleContext();
  const [entries, setEntries] = useState<CatalogEntryDto[]>([]);
  const [defaultEntry, setDefaultEntry] = useState('');
  const [fallbackEntry, setFallbackEntry] = useState('');
  const [overrideAgent, setOverrideAgent] = useState('');
  const [overrides, setOverrides] = useState<Record<string, string>>({});
  const [status, setStatus] = useState<'idle' | 'saved' | 'error'>('idle');

  useEffect(() => {
    fetchEffectiveCatalog(workspaceId)
      .then((all) => setEntries(all.filter((entry) => entry.enabled)))
      .catch(() => setEntries([]));
    fetchModelPolicy(workspaceId)
      .then((policy) => {
        setDefaultEntry(policy.default_entry_id ?? '');
        setFallbackEntry(policy.fallback_entry_id ?? '');
        setOverrides(policy.agent_overrides);
      })
      .catch(() => undefined);
  }, [workspaceId]);

  const label = (entry: CatalogEntryDto) => `${entry.provider} / ${entry.model_id}`;

  const handleSave = async () => {
    if (!defaultEntry) return;
    setStatus('idle');
    try {
      const saved = await updateModelPolicy(workspaceId, {
        default_entry_id: defaultEntry,
        fallback_entry_id: fallbackEntry || null,
        agent_overrides: overrides,
      });
      setDefaultEntry(saved.default_entry_id ?? '');
      setFallbackEntry(saved.fallback_entry_id ?? '');
      setOverrides(saved.agent_overrides);
      setStatus('saved');
    } catch {
      setStatus('error');
    }
  };

  return (
    <section className="ai-model-policy">
      <h2>{t.aiModelPolicyTitle}</h2>
      <p className="ai-model-policy-hint">{t.aiModelPolicyHint}</p>
      <label>
        {t.aiModelPolicyDefaultLabel}
        <select value={defaultEntry} onChange={(e) => setDefaultEntry(e.target.value)}>
          <option value="">—</option>
          {entries.map((entry) => <option key={entry.id} value={entry.id}>{label(entry)}</option>)}
        </select>
      </label>
      <label>
        {t.aiModelPolicyFallbackLabel}
        <select value={fallbackEntry} onChange={(e) => setFallbackEntry(e.target.value)}>
          <option value="">—</option>
          {entries.map((entry) => <option key={entry.id} value={entry.id}>{label(entry)}</option>)}
        </select>
      </label>
      <div className="ai-model-policy-overrides">
        <h3>{t.aiModelPolicyOverridesTitle}</h3>
        {Object.entries(overrides).map(([agentId, entryId]) => (
          <p key={agentId}>
            <code>{agentId}</code> → {entries.find((entry) => entry.id === entryId) ? label(entries.find((entry) => entry.id === entryId)!) : entryId}{' '}
            <Button variant="secondary" onClick={() => setOverrides(({ [agentId]: _removed, ...rest }) => rest)}>
              {t.aiModelPolicyOverrideRemove}
            </Button>
          </p>
        ))}
        <label>
          {t.aiModelPolicyOverrideAgentLabel}
          <input value={overrideAgent} onChange={(e) => setOverrideAgent(e.target.value)} placeholder="idea-analyst" />
        </label>
        <Button
          variant="secondary"
          onClick={() => {
            if (overrideAgent && defaultEntry) {
              setOverrides((current) => ({ ...current, [overrideAgent]: fallbackEntry || defaultEntry }));
              setOverrideAgent('');
            }
          }}
        >
          {t.aiModelPolicyOverrideAdd}
        </Button>
      </div>
      <Button onClick={handleSave} disabled={!defaultEntry}>{t.aiModelPolicySave}</Button>
      {status === 'saved' && <p role="status">{t.aiModelPolicySaved}</p>}
      {status === 'error' && <p role="alert">{t.aiModelPolicyError}</p>}
    </section>
  );
}
