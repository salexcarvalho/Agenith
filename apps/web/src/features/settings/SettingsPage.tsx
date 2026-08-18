import { Gear } from '@phosphor-icons/react';
import { useSearchParams } from 'react-router';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { PageHeader } from '../../ui/PageHeader';
import { Tabs } from '../../ui/Tabs';
import { AccountSettings } from './AccountSettings';
import { OrganizationSettings } from './OrganizationSettings';
import { WorkspaceProjectSettings } from './WorkspaceProjectSettings';

const TAB_IDS = ['account', 'organization', 'workspace'] as const;
type Tab = (typeof TAB_IDS)[number];

/** Settings, grouped by the scope each setting applies to.
 *
 *  The active tab lives in the query string so a section can be linked to directly — settings
 *  are the kind of place people send each other to. */
export function SettingsPage() {
  const { t } = useLocaleContext();
  const [searchParams, setSearchParams] = useSearchParams();
  const requested = searchParams.get('tab');
  const active: Tab = TAB_IDS.includes(requested as Tab) ? (requested as Tab) : 'account';

  return (
    <section className="settings-page">
      <PageHeader icon={Gear} title={t.navSettings} />
      <Tabs
        label={t.settingsSectionsLabel}
        activeId={active}
        onSelect={(id) => setSearchParams({ tab: id }, { replace: true })}
        tabs={[
          { id: 'account', label: t.settingsAccountTab, panel: <AccountSettings /> },
          {
            id: 'organization',
            label: t.settingsOrganizationTab,
            panel: (
              <>
                <p className="page-header-description">{t.settingsOrganizationDescription}</p>
                <OrganizationSettings />
              </>
            ),
          },
          {
            id: 'workspace',
            label: t.settingsWorkspaceProjectTab,
            panel: <WorkspaceProjectSettings />,
          },
        ]}
      />
    </section>
  );
}
