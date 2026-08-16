import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { ModelCatalogList } from './ModelCatalogList';
import { PricingMetadataForm } from './PricingMetadataForm';
import { ProviderCredentialForm } from './ProviderCredentialForm';
import { UsageDashboard } from './UsageDashboard';
import { WorkspaceOverridePanel } from './WorkspaceOverridePanel';
import { ConnectionPanel } from '../integrations/github/ConnectionPanel';

export function AIAdminPage() {
  const { t } = useLocaleContext();
  const { status, current } = useTenancyContext();
  const [organizationId, setOrganizationId] = useState<string | null>(null);
  const [error, setError] = useState(false);
  useEffect(() => {
    if (status !== 'ready' || !current) return;
    fetch(`/workspaces/${current.workspace_id}`, { credentials: 'include' }).then((response) => {
      if (!response.ok) throw new Error();
      return response.json();
    }).then((workspace) => setOrganizationId(workspace.organization_id)).catch(() => setError(true));
  }, [current, status]);
  return <section className="ai-admin-page"><h1>{t.navAIAdmin}</h1><p>{t.aiAdminScopeNote}</p>
    {error && <p className="state-error" role="alert">{t.aiAdminContextError}</p>}
    {!error && !organizationId && <p className="state-loading" role="status">{t.shellLoadingContext}</p>}
    {organizationId && current && <div className="workspace-module-grid">
      <ConnectionPanel orgId={organizationId} />
      <ProviderCredentialForm organizationId={organizationId} /><ModelCatalogList organizationId={organizationId} />
      <PricingMetadataForm organizationId={organizationId} /><WorkspaceOverridePanel workspaceId={current.workspace_id} canGrantPermission />
      <UsageDashboard organizationId={organizationId} />
    </div>}
  </section>;
}
