import { useLocaleContext } from '../../i18n/LocaleProvider';
import { NotificationInbox } from './NotificationInbox';
import { NotificationPreferencesPanel } from './NotificationPreferencesPanel';

export function NotificationsPage() {
  const { t } = useLocaleContext();
  return <section className="notifications-page"><h1>{t.navNotifications}</h1><div className="workspace-module-grid"><NotificationInbox /><NotificationPreferencesPanel /></div></section>;
}
