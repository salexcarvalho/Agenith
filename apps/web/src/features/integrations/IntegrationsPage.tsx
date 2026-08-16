import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useTenancyContext } from '../../shell/useTenancyContext';
import { RepositoryLinkSelector } from './github/RepositoryLinkSelector';

/** Project-scoped Integrations screen. Repository linking belongs here; organization-OWNER
 * credential connection/revocation is intentionally composed in `/ai-admin` after feature 024
 * added the membership-protected Workspace→Organization resolver. */
export function IntegrationsPage() {
  const { t } = useLocaleContext();
  const { status, current } = useTenancyContext();

  if (status !== 'ready' || !current) {
    return (
      <section className="integrations-page">
        <h1>{t.navIntegrations}</h1>
        <p className="state-empty">{t.shellNoProjectContext}</p>
      </section>
    );
  }

  return (
    <section className="integrations-page">
      <h1>{t.navIntegrations}</h1>
      <RepositoryLinkSelector projectId={current.id} />
    </section>
  );
}
