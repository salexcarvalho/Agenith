import { Link, useLocation } from 'react-router';
import { useLocaleContext } from '../i18n/LocaleProvider';
import { NAV_ITEMS } from './routes';

interface SidebarProps {
  id?: string;
}

export function Sidebar({ id }: SidebarProps) {
  const { t } = useLocaleContext();
  const location = useLocation();

  return (
    <nav id={id} className="shell-sidebar" aria-label={t.shellNavLabel}>
      <ul>
        {NAV_ITEMS.map((item) => {
          const isActive = location.pathname === item.path;
          return (
            <li key={item.path}>
              <Link
                to={item.path}
                aria-current={isActive ? 'page' : undefined}
                className={item.available ? 'shell-nav-link' : 'shell-nav-link shell-nav-link-unavailable'}
              >
                <span>{t[item.labelKey]}</span>
                {!item.available && <span className="shell-nav-badge">{t.notYetAvailable}</span>}
              </Link>
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
