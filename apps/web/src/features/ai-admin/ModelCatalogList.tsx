import { FormEvent, useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { CatalogEntryDto, listCatalog, registerModel, setModelEnabled } from './api/aiAdminClient';

const SUPPORTED_PROVIDERS = ['openai', 'anthropic', 'google', 'nvidia'];

interface ModelCatalogListProps {
  organizationId: string;
}

/** Register/enable/disable catalog entries. New entries default to disabled (FR-007). */
export function ModelCatalogList({ organizationId }: ModelCatalogListProps) {
  const { t } = useLocaleContext();
  const [entries, setEntries] = useState<CatalogEntryDto[]>([]);
  const [provider, setProvider] = useState(SUPPORTED_PROVIDERS[0]);
  const [modelId, setModelId] = useState('');

  const refresh = () => {
    listCatalog(organizationId).then(setEntries).catch(() => setEntries([]));
  };

  useEffect(refresh, [organizationId]);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    try {
      await registerModel(organizationId, { provider, modelId });
      setModelId('');
      refresh();
    } catch {
      // no_credential_for_provider or validation error — surfaced via empty submit no-op
    }
  };

  const toggle = async (entry: CatalogEntryDto) => {
    await setModelEnabled(organizationId, entry.id, !entry.enabled);
    refresh();
  };

  return (
    <section className="ai-admin-catalog">
      <h2>{t.aiAdminCatalogTitle}</h2>

      {entries.length === 0 ? (
        <p>{t.aiAdminNoCatalogEntries}</p>
      ) : (
        <ul>
          {entries.map((entry) => (
            <li key={entry.id}>
              <span>{entry.provider}</span> / <span>{entry.model_id}</span>
              <Button variant="secondary" onClick={() => toggle(entry)}>
                {entry.enabled ? t.aiAdminDisableModel : t.aiAdminEnableModel}
              </Button>
            </li>
          ))}
        </ul>
      )}

      <form onSubmit={handleSubmit}>
        <label>
          {t.aiAdminProviderLabel}
          <select value={provider} onChange={(event) => setProvider(event.target.value)}>
            {SUPPORTED_PROVIDERS.map((p) => (
              <option key={p} value={p}>
                {p}
              </option>
            ))}
          </select>
        </label>
        <label>
          {t.aiAdminModelIdLabel}
          <input value={modelId} onChange={(event) => setModelId(event.target.value)} />
        </label>
        <Button type="submit">{t.aiAdminRegisterModelSubmit}</Button>
      </form>
    </section>
  );
}
