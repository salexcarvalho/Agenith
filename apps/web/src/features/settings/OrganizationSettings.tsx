import { useLocaleContext } from '../../i18n/LocaleProvider';
import { useOrganizationId } from '../../shell/useOrganizationId';
import { Card } from '../../ui/Card';
import { ModelCatalogList } from '../ai/settings/ModelCatalogList';
import { PricingMetadataForm } from '../ai/settings/PricingMetadataForm';
import { ProviderCredentialForm } from '../ai/settings/ProviderCredentialForm';

/** Organization-scoped configuration.
 *
 *  These three panels used to live on the AI screen, which made them read as part of an AI
 *  report rather than as settings an organization owner administers. They are settings, so
 *  they belong under Settings, grouped by the scope they apply to. */
export function OrganizationSettings() {
  const { t } = useLocaleContext();
  const { status, organizationId } = useOrganizationId();

  if (status === 'error') {
    return (
      <p className="state-empty" role="status">
        {t.settingsOrganizationForbidden}
      </p>
    );
  }

  if (status === 'loading') {
    return (
      <p className="state-loading" role="status">
        {t.shellLoadingContext}
      </p>
    );
  }

  return (
    <div className="workspace-module-grid">
      <Card>
        <ProviderCredentialForm organizationId={organizationId} />
      </Card>
      <Card>
        <ModelCatalogList organizationId={organizationId} />
      </Card>
      <Card>
        <PricingMetadataForm organizationId={organizationId} />
      </Card>
    </div>
  );
}
