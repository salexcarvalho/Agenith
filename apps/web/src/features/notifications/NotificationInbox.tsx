import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { listNotifications, markRead, NotificationDto } from './api/notificationsClient';

/** Lists the requester's own notifications and lets them mark one read (feature 017,
 * FR-001/FR-002/FR-013/FR-014 — always the requester's own data, FR-017). */
export function NotificationInbox() {
  const { t } = useLocaleContext();
  const [notifications, setNotifications] = useState<NotificationDto[]>([]);
  const [unreadOnly, setUnreadOnly] = useState(false);

  const refresh = () => {
    listNotifications(unreadOnly).then(setNotifications).catch(() => setNotifications([]));
  };

  useEffect(refresh, [unreadOnly]);

  const handleMarkRead = async (id: string) => {
    await markRead(id);
    refresh();
  };

  return (
    <section className="notifications-inbox">
      <h2>{t.notificationsInboxTitle}</h2>
      <label>
        <input type="checkbox" checked={unreadOnly} onChange={(e) => setUnreadOnly(e.target.checked)} />
        {t.notificationsUnreadOnlyLabel}
      </label>
      {notifications.length === 0 ? (
        <p className="state-empty">{t.notificationsEmpty}</p>
      ) : (
        <ul>
          {notifications.map((n) => (
            <li key={n.id}>
              <span>{n.event_type}</span>
              {!n.read && (
                <Button variant="tertiary" onClick={() => handleMarkRead(n.id)}>
                  {t.notificationsMarkReadSubmit}
                </Button>
              )}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
