import { Bell } from '@phosphor-icons/react';
import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { DataTable } from '../../ui/DataTable';
import { listNotifications, markRead, NotificationDto } from './api/notificationsClient';

/** Lists the requester's own notifications and lets them mark one read (feature 017,
 * FR-001/FR-002/FR-013/FR-014 — always the requester's own data, FR-017). */
export function NotificationInbox() {
  const { t, locale } = useLocaleContext();
  const [notifications, setNotifications] = useState<NotificationDto[]>([]);
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [loading, setLoading] = useState(true);

  const refresh = () => {
    setLoading(true);
    listNotifications(unreadOnly)
      .then(setNotifications)
      .catch(() => setNotifications([]))
      .finally(() => setLoading(false));
  };

  useEffect(refresh, [unreadOnly]);

  const handleMarkRead = async (id: string) => {
    await markRead(id);
    refresh();
  };

  return (
    <section className="notifications-inbox">
      <h2>{t.notificationsInboxTitle}</h2>
      <label className="notifications-unread-filter">
        <input type="checkbox" checked={unreadOnly} onChange={(e) => setUnreadOnly(e.target.checked)} />
        {t.notificationsUnreadOnlyLabel}
      </label>
      <DataTable
        caption={t.notificationsInboxTitle}
        loading={loading}
        columns={[
          { key: 'event_type', header: t.notificationsEventColumn },
          {
            key: 'created_at',
            header: t.notificationsReceivedColumn,
            render: (notification) =>
              notification.created_at
                ? new Intl.DateTimeFormat(locale, { dateStyle: 'medium', timeStyle: 'short' }).format(
                    new Date(notification.created_at),
                  )
                : '—',
          },
        ]}
        rows={notifications}
        rowKey={(notification) => notification.id}
        empty={{ icon: Bell, message: t.notificationsEmpty }}
        rowActions={(notification) =>
          notification.read ? null : (
            <Button variant="tertiary" onClick={() => handleMarkRead(notification.id)}>
              {t.notificationsMarkReadSubmit}
            </Button>
          )
        }
      />
    </section>
  );
}
