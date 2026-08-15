import { useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { ContextDto, requestExport } from './api/speckitClient';

interface ExportReviewProps {
  projectId: string;
  context: ContextDto;
}

/** Requests final export — gated by 013's approval engine (feature 015, FR-007/FR-008). A
 * pending request never produces an export directly here; the export appears in history once an
 * eligible approver decides it elsewhere (013's own inbox). */
export function ExportReview({ projectId, context }: ExportReviewProps) {
  const { t } = useLocaleContext();
  const [status, setStatus] = useState<string | null>(null);

  const handleRequestExport = async () => {
    const result = await requestExport(projectId, context.id);
    setStatus(result.status ?? (result.id ? 'exported' : 'pending_approval'));
  };

  return (
    <section className="speckit-export-review">
      <h2>{t.speckitExportReviewTitle}</h2>
      <pre>{context.content_snapshot}</pre>
      {!context.submitted_for_export && (
        <Button variant="primary" onClick={handleRequestExport}>
          {t.speckitRequestExportSubmit}
        </Button>
      )}
      {status === 'pending_approval' && <p>{t.speckitExportPendingApproval}</p>}
      {status === 'exported' && <p>{t.speckitExportFinalized}</p>}
    </section>
  );
}
