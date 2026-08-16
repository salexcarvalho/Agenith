import { useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { AccountSettings } from './AccountSettings';
import { ProjectWorkspaceSettings } from './ProjectWorkspaceSettings';
import { TenancyManagement } from './TenancyManagement';

type Tab = 'account' | 'project' | 'tenancy';

export function SettingsPage() {
  const { t } = useLocaleContext();
  const [tab, setTab] = useState<Tab>('account');

  return (
    <section className="settings-page">
      <h1>{t.navSettings}</h1>
      <div className="settings-tabs" role="tablist">
        <button
          type="button"
          role="tab"
          aria-selected={tab === 'account'}
          onClick={() => setTab('account')}
        >
          {t.settingsAccountTab}
        </button>
        <button
          type="button"
          role="tab"
          aria-selected={tab === 'project'}
          onClick={() => setTab('project')}
        >
          {t.settingsProjectTab}
        </button>
        <button type="button" role="tab" aria-selected={tab === 'tenancy'} onClick={() => setTab('tenancy')}>
          {t.settingsTenancyTab}
        </button>
      </div>
      {tab === 'account' ? <AccountSettings /> : tab === 'project' ? <ProjectWorkspaceSettings /> : <TenancyManagement />}
    </section>
  );
}
