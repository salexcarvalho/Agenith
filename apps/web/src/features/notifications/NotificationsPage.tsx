import { Bell } from '@phosphor-icons/react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Card } from '../../ui/Card';
import { PageHeader } from '../../ui/PageHeader';
import { NotificationInbox } from './NotificationInbox';
import { NotificationPreferencesPanel } from './NotificationPreferencesPanel';

export function NotificationsPage() {
  const { t } = useLocaleContext();
  return <section className="notifications-page">
    <PageHeader icon={Bell} title={t.navNotifications} description={t.notificationsPageDescription} />
    <div className="workspace-module-grid">
      <Card><NotificationInbox /></Card>
      <Card><NotificationPreferencesPanel /></Card>
    </div>
  </section>;
}
