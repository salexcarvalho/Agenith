import { FormEvent, useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import {
  configureProviderCredential,
  listProviders,
  ProviderListEntryDto,
  removeProviderCredential,
} from './api/aiAdminClient';

const SUPPORTED_PROVIDERS = ['openai', 'anthropic', 'google', 'nvidia'];

interface ProviderCredentialFormProps {
  organizationId: string;
}

/** Configure/rotate/remove a provider credential. Never echoes the submitted key back (FR-003). */
export function ProviderCredentialForm({ organizationId }: ProviderCredentialFormProps) {
  const { t } = useLocaleContext();
  const [providers, setProviders] = useState<ProviderListEntryDto[]>([]);
  const [provider, setProvider] = useState(SUPPORTED_PROVIDERS[0]);
  const [apiKey, setApiKey] = useState('');
  const [error, setError] = useState<string | null>(null);

  const refresh = () => {
    listProviders(organizationId).then(setProviders).catch(() => setProviders([]));
  };

  useEffect(refresh, [organizationId]);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    setError(null);
    try {
      await configureProviderCredential(organizationId, provider, apiKey);
      setApiKey('');
      refresh();
    } catch {
      setError('invalid_key_format');
    }
  };

  const handleRemove = async (providerName: string) => {
    await removeProviderCredential(organizationId, providerName);
    refresh();
  };

  return (
    <section className="ai-admin-providers">
      <h2>{t.aiAdminProvidersTitle}</h2>

      {providers.length === 0 ? (
        <p>{t.aiAdminNoProviders}</p>
      ) : (
        <ul>
          {providers.map((p) => (
            <li key={p.provider}>
              <span>{p.provider}</span> — <span>{p.masked_display}</span> — {p.model_count}{' '}
              {t.aiAdminModelCountLabel}
              <Button variant="tertiary" onClick={() => handleRemove(p.provider)}>
                {t.aiAdminRemoveCredential}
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
          {t.aiAdminApiKeyLabel}
          <input
            type="password"
            value={apiKey}
            onChange={(event) => setApiKey(event.target.value)}
            autoComplete="off"
          />
        </label>
        <Button type="submit">{t.aiAdminConfigureSubmit}</Button>
        {error && <p role="alert">{error}</p>}
      </form>
    </section>
  );
}
