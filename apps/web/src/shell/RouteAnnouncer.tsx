import { useEffect, useState } from 'react';
import { useLocation } from 'react-router';
import { useLocaleContext } from '../i18n/LocaleProvider';
import { NAV_ITEMS } from './routes';

/** Announces the destination after a client-side navigation.
 *
 *  A full page load makes a screen reader read the new document; a SPA route change replaces
 *  the content silently, so a keyboard/screen-reader user activates a nav item and hears
 *  nothing. This mirrors what the browser would have said, and updates `document.title` for
 *  the same reason — the tab and the history entry were stuck on the app name. */
export function RouteAnnouncer() {
  const { t } = useLocaleContext();
  const location = useLocation();
  const [message, setMessage] = useState('');

  useEffect(() => {
    // Longest match wins, so `/ai-usage` is not announced as `/ai`. An exact match is the
    // section itself; anything deeper is a record inside it, and saying just the section name
    // would tell the user they are somewhere they are not.
    const item = NAV_ITEMS.filter((entry) => location.pathname === entry.path || location.pathname.startsWith(`${entry.path}/`))
      .sort((a, b) => b.path.length - a.path.length)[0];
    if (!item) return;

    const section = t[item.labelKey];
    const isDetail = location.pathname !== item.path;
    const name = isDetail ? `${section} — ${t.routeAnnouncerDetail}` : section;

    document.title = `${name} · ${t.title}`;
    setMessage(name);
  }, [location.pathname, t]);

  return (
    // `aria-live` without `role="status"`: the role is equivalent for announcement, but it
    // also picks up the styled status-message rule in shell.css, which this must not be.
    <p className="visually-hidden" aria-live="polite">
      {message}
    </p>
  );
}
