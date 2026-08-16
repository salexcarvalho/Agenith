import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { Button } from '../../ui/Button';
import { listPreferences, PreferenceDto, setPreference } from './api/notificationsClient';

/** Configures per-category email preferences (feature 017, FR-010/FR-011/FR-012). Security-
 * sensitive categories never appear here — they cannot be configured (server-enforced, this
 * panel doesn't need to pre-filter, the list it receives already excludes them). */
export function NotificationPreferencesPanel() {
  const { t } = useLocaleContext();
  const [preferences, setPreferences] = useState<PreferenceDto[]>([]);

  const refresh = () => {
    listPreferences().then(setPreferences).catch(() => setPreferences([]));
  };

  useEffect(refresh, []);

  const handleToggle = async (category: string, current: boolean) => {
    await setPreference(category, !current);
    refresh();
  };

  return (
    <section className="notifications-preferences-panel">
      <h2>{t.notificationsPreferencesTitle}</h2>
      {preferences.length === 0 ? (
        <p className="state-empty">{t.notificationsNoPreferences}</p>
      ) : (
        <ul>
          {preferences.map((pref) => (
            <li key={pref.category}>
              <span>{pref.category}</span>
              <Button variant="secondary" onClick={() => handleToggle(pref.category, pref.email_enabled)}>
                {pref.email_enabled ? t.notificationsDisableEmailSubmit : t.notificationsEnableEmailSubmit}
              </Button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
