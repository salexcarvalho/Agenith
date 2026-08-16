import { Sparkle } from '@phosphor-icons/react';
import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { Card } from '../../ui/Card';
import { PageHeader } from '../../ui/PageHeader';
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
  return <section className="ai-admin-page">
    <PageHeader icon={Sparkle} title={t.navAIAdmin} description={t.aiAdminScopeNote} />
    {error && <p className="state-error" role="alert">{t.aiAdminContextError}</p>}
    {!error && !organizationId && <p className="state-loading" role="status">{t.shellLoadingContext}</p>}
    {organizationId && current && <div className="workspace-module-grid">
      <Card><ConnectionPanel orgId={organizationId} /></Card>
      <Card><ProviderCredentialForm organizationId={organizationId} /></Card>
      <Card><ModelCatalogList organizationId={organizationId} /></Card>
      <Card><PricingMetadataForm organizationId={organizationId} /></Card>
      <Card><WorkspaceOverridePanel workspaceId={current.workspace_id} canGrantPermission /></Card>
      <Card><UsageDashboard organizationId={organizationId} /></Card>
    </div>}
  </section>;
}
