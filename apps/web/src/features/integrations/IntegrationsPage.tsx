import { GitBranch } from '@phosphor-icons/react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useOrganizationId } from '../../shell/useOrganizationId';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { Card } from '../../ui/Card';
import { PageHeader } from '../../ui/PageHeader';
import { ConnectionPanel } from './github/ConnectionPanel';
import { RepositoryLinkSelector } from './github/RepositoryLinkSelector';
import { SyncSettingsPanel } from './github/SyncSettingsPanel';

/** Integrations, both scopes in one place.
 *
 *  The organization-level GitHub credential used to be composed into the AI screen instead —
 *  a comment here even said so. Connecting an account and linking a repository are two halves
 *  of the same task, so splitting them across two unrelated screens made the flow impossible
 *  to follow. */
export function IntegrationsPage() {
  const { t } = useLocaleContext();
  const { status, current } = useTenancyContext();
  const organization = useOrganizationId();

  if (status !== 'ready' || !current) {
    return (
      <section className="integrations-page content-narrow">
        <PageHeader icon={GitBranch} title={t.navIntegrations} />
        <p className="state-empty">{t.shellNoProjectContext}</p>
      </section>
    );
  }

  return (
    <section className="integrations-page">
      <PageHeader icon={GitBranch} title={t.navIntegrations} description={t.integrationsPageDescription} />
      <div className="workspace-module-grid">
        {organization.status === 'ready' && (
          <Card>
            <ConnectionPanel orgId={organization.organizationId} />
          </Card>
        )}
        <Card>
          <RepositoryLinkSelector projectId={current.id} />
        </Card>
        <Card>
          <SyncSettingsPanel projectId={current.id} />
        </Card>
      </div>
    </section>
  );
}
