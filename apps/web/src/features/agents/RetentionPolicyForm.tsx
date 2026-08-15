import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { fetchProjectMemory, setRetentionPolicy } from './api/agentsClient';

interface RetentionPolicyFormProps {
  projectId: string;
}

/** Sets a Project's memory retention window (feature 014, FR-010/FR-011). A blank window means
 * no expiry — memory is retained indefinitely until explicitly deleted. */
export function RetentionPolicyForm({ projectId }: RetentionPolicyFormProps) {
  const { t } = useLocaleContext();
  const [windowDays, setWindowDays] = useState('');
  const [recordCount, setRecordCount] = useState<number | null>(null);

  useEffect(() => {
    fetchProjectMemory(projectId).then((records) => setRecordCount(records.length)).catch(() => setRecordCount(null));
  }, [projectId]);

  const handleSubmit = async () => {
    const parsed = windowDays.trim() === '' ? null : Number(windowDays);
    await setRetentionPolicy(projectId, parsed);
  };

  return (
    <section className="agents-memory-retention">
      <h2>{t.agentsRetentionPolicyTitle}</h2>
      <label>
        {t.agentsRetentionWindowLabel}
        <input
          type="number"
          min={0}
          value={windowDays}
          onChange={(e) => setWindowDays(e.target.value)}
          placeholder={t.agentsRetentionWindowPlaceholder}
        />
      </label>
      <Button variant="primary" onClick={handleSubmit}>
        {t.agentsRetentionSubmit}
      </Button>
      {recordCount !== null && <p>{t.agentsRetentionRecordCount.replace('{count}', String(recordCount))}</p>}
    </section>
  );
}
