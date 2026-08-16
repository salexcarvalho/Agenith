import { GitBranch } from '@phosphor-icons/react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { Card } from '../../ui/Card';
import { PageHeader } from '../../ui/PageHeader';
import { RepositoryLinkSelector } from './github/RepositoryLinkSelector';

/** Project-scoped Integrations screen. Repository linking belongs here; organization-OWNER
 * credential connection/revocation is intentionally composed in `/ai-admin` after feature 024
 * added the membership-protected Workspace→Organization resolver. */
export function IntegrationsPage() {
  const { t } = useLocaleContext();
  const { status, current } = useTenancyContext();

  if (status !== 'ready' || !current) {
    return (
      <section className="integrations-page content-narrow">
        <PageHeader icon={GitBranch} title={t.navIntegrations} />
        <p className="state-empty">{t.shellNoProjectContext}</p>
      </section>
    );
  }

  return (
    <section className="integrations-page content-narrow">
      <PageHeader icon={GitBranch} title={t.navIntegrations} description={t.integrationsPageDescription} />
      <Card>
        <RepositoryLinkSelector projectId={current.id} />
      </Card>
    </section>
  );
}
