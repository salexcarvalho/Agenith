import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { UsageDashboardDto, fetchUsageDashboard } from './api/aiAdminClient';

interface UsageDashboardProps {
  organizationId: string;
}

/** Scoped usage/cost aggregate dashboard (feature 011, FR-012/FR-013).
 *
 * `cost_is_estimate` is always rendered explicitly — a structural reinforcement of FR-010's
 * labeling requirement, not just UI copy.
 */
export function UsageDashboard({ organizationId }: UsageDashboardProps) {
  const { t } = useLocaleContext();
  const [dashboard, setDashboard] = useState<UsageDashboardDto | null>(null);

  useEffect(() => {
    fetchUsageDashboard(organizationId).then(setDashboard).catch(() => setDashboard(null));
  }, [organizationId]);

  if (!dashboard) {
    return <section className="ai-admin-usage-dashboard" />;
  }

  return (
    <section className="ai-admin-usage-dashboard">
      <h2>{t.aiAdminUsageDashboardTitle}</h2>
      <p>
        {t.aiAdminTotalEstimatedCostLabel}: {dashboard.total_estimated_cost}
      </p>
      {dashboard.cost_is_estimate && <p>{t.aiAdminCostIsEstimateNote}</p>}

      <h3>{t.aiAdminByProviderLabel}</h3>
      <ul>
        {dashboard.total_by_provider.map((row) => (
          <li key={row.provider}>
            {row.provider}: {row.estimated_cost}
          </li>
        ))}
      </ul>

      <h3>{t.aiAdminByModelLabel}</h3>
      <ul>
        {dashboard.total_by_model.map((row) => (
          <li key={row.model_id}>
            {row.model_id}: {row.estimated_cost}
          </li>
        ))}
      </ul>

      <h3>{t.aiAdminByUserLabel}</h3>
      <ul>
        {dashboard.total_by_user.map((row) => (
          <li key={row.user_id}>
            {row.user_id}: {row.estimated_cost}
          </li>
        ))}
      </ul>
    </section>
  );
}
