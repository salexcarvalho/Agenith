import { FormEvent, useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { PricingEntryDto, listPricing, setPricing } from './api/aiAdminClient';

const SUPPORTED_PROVIDERS = ['openai', 'anthropic', 'google', 'nvidia'];

interface PricingMetadataFormProps {
  organizationId: string;
}

/** Organization-OWNER-only pricing metadata CRUD (feature 011, FR-008). */
export function PricingMetadataForm({ organizationId }: PricingMetadataFormProps) {
  const { t } = useLocaleContext();
  const [entries, setEntries] = useState<PricingEntryDto[]>([]);
  const [provider, setProvider] = useState(SUPPORTED_PROVIDERS[0]);
  const [modelId, setModelId] = useState('');
  const [inputRate, setInputRate] = useState('');
  const [outputRate, setOutputRate] = useState('');

  const refresh = () => {
    listPricing(organizationId).then(setEntries).catch(() => setEntries([]));
  };

  useEffect(refresh, [organizationId]);

  const handleSubmit = async (event: FormEvent) => {
    event.preventDefault();
    try {
      await setPricing(organizationId, {
        provider,
        modelId,
        inputTokenRate: Number(inputRate),
        outputTokenRate: Number(outputRate),
      });
      setModelId('');
      setInputRate('');
      setOutputRate('');
      refresh();
    } catch {
      // validation/authorization error — surfaced via no-op, mirrors ModelCatalogList's pattern
    }
  };

  return (
    <section className="ai-admin-pricing">
      <h2>{t.aiAdminPricingTitle}</h2>

      {entries.length === 0 ? (
        <p>{t.aiAdminNoPricing}</p>
      ) : (
        <ul>
          {entries.map((entry) => (
            <li key={`${entry.provider}-${entry.model_id}`}>
              <span>{entry.provider}</span> / <span>{entry.model_id}</span> —{' '}
              <span>{entry.input_token_rate}</span> / <span>{entry.output_token_rate}</span>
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
        <label>
          {t.aiAdminInputRateLabel}
          <input
            type="number"
            step="any"
            value={inputRate}
            onChange={(event) => setInputRate(event.target.value)}
          />
        </label>
        <label>
          {t.aiAdminOutputRateLabel}
          <input
            type="number"
            step="any"
            value={outputRate}
            onChange={(event) => setOutputRate(event.target.value)}
          />
        </label>
        <Button type="submit">{t.aiAdminSavePricingSubmit}</Button>
      </form>
    </section>
  );
}
