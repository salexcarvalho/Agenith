import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { fetchProjectUsage, type ProjectUsageDto } from './api/aiAdminClient';

interface ProjectUsageReportProps {
  projectId: string;
}

/** Project-scoped AI usage report (feature 026, closing the GET /projects/{id}/ai/usage gap) —
 * reachable by any Project member, unlike the Organization-admin-gated `UsageDashboard`. */
export function ProjectUsageReport({ projectId }: ProjectUsageReportProps) {
  const { t } = useLocaleContext();
  const [usage, setUsage] = useState<ProjectUsageDto | null>(null);

  useEffect(() => {
    fetchProjectUsage(projectId).then(setUsage).catch(() => setUsage(null));
  }, [projectId]);

  if (!usage) {
    return <section className="ai-project-usage-report" />;
  }

  const totalCost = usage.records.reduce((sum, r) => sum + (r.estimated_cost ?? 0), 0);
  const hasEstimateGap = usage.records.some((r) => !r.estimated_cost_available);

  return (
    <section className="ai-project-usage-report">
      <h2>{t.aiProjectUsageTitle}</h2>
      {usage.records.length === 0 ? (
        <p className="state-empty">{t.aiProjectUsageEmpty}</p>
      ) : (
        <>
          <p>{t.aiProjectUsageRequestCount}: {usage.records.length}</p>
          <p>{t.aiAdminTotalEstimatedCostLabel}: {totalCost}</p>
          {hasEstimateGap && <p>{t.aiAdminCostIsEstimateNote}</p>}
        </>
      )}
    </section>
  );
}
