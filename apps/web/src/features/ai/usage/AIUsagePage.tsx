import { ChartLineUp } from '@phosphor-icons/react';
import { useLocaleContext } from '../../../i18n/LocaleProvider';
import { useOrganizationId } from '../../../shell/useOrganizationId';
import { useTenancyContext } from '../../../shell/useTenancyContext';
import { Card } from '../../../ui/Card';
import { PageHeader } from '../../../ui/PageHeader';
import { ProjectUsageReport } from './ProjectUsageReport';
import { UsageDashboard } from './UsageDashboard';

/** Reporting screen for AI consumption and cost.
 *
 *  This used to be `/ai-admin` and carried six panels of unrelated scope: organization
 *  credentials, the model catalog, pricing, a workspace override and the GitHub connection all
 *  sat beside the usage report. Those are configuration and now live in Settings (organization
 *  and workspace tabs) and in Integrations. What remains here is what this screen is actually
 *  for — reading consumption, not changing settings. */
export function AIUsagePage() {
  const { t } = useLocaleContext();
  const { current } = useTenancyContext();
  const { status, organizationId } = useOrganizationId();

  return (
    <section className="ai-usage-page">
      <PageHeader icon={ChartLineUp} title={t.navAIUsage} description={t.aiUsagePageDescription} />
      {status === 'error' && (
        <p className="state-error" role="alert">
          {t.aiAdminContextError}
        </p>
      )}
      {status === 'loading' && (
        <p className="state-loading" role="status">
          {t.shellLoadingContext}
        </p>
      )}
      {status === 'ready' && current && (
        <div className="workspace-module-grid">
          <Card>
            <UsageDashboard organizationId={organizationId} />
          </Card>
          <Card>
            <ProjectUsageReport projectId={current.id} />
          </Card>
        </div>
      )}
    </section>
  );
}
