import { CaretLineLeft, CaretLineRight } from '@phosphor-icons/react';
import { Link, useLocation } from 'react-router';
import { useLocaleContext } from '../i18n/LocaleProvider';
import { NAV_ITEMS, NAV_SECTION_LABEL_KEYS } from './routes';
import { useSidebarCollapse } from './useSidebarCollapse';

interface SidebarProps {
  id?: string;
}

export function Sidebar({ id }: SidebarProps) {
  const { t } = useLocaleContext();
  const location = useLocation();
  const { collapsed, toggle } = useSidebarCollapse();

  let lastSection = NAV_ITEMS[0]?.section;

  return (
    <nav id={id} className="shell-sidebar" aria-label={t.shellNavLabel} data-collapsed={collapsed}>
      <ul>
        {NAV_ITEMS.map((item, index) => {
          const isActive = location.pathname === item.path;
          const showDivider = index > 0 && item.section !== lastSection;
          lastSection = item.section;
          const Icon = item.icon;

          return (
            <li key={item.path}>
              {showDivider && item.section && (
                <div className="shell-nav-section-label" role="separator">
                  {t[NAV_SECTION_LABEL_KEYS[item.section]]}
                </div>
              )}
              {showDivider && !item.section && <div className="shell-nav-divider" role="separator" aria-hidden="true" />}
              <Link
                to={item.path}
                aria-current={isActive ? 'page' : undefined}
                title={collapsed ? t[item.labelKey] : undefined}
                className={item.available ? 'shell-nav-link' : 'shell-nav-link shell-nav-link-unavailable'}
              >
                <Icon className="shell-nav-icon" size={18} weight="regular" aria-hidden="true" />
                <span className="shell-nav-label">{t[item.labelKey]}</span>
                {!item.available && <span className="shell-nav-badge">{t.notYetAvailable}</span>}
              </Link>
            </li>
          );
        })}
      </ul>
      <button type="button" className="shell-sidebar-collapse-toggle" onClick={toggle} aria-label={collapsed ? t.sidebarExpandLabel : t.sidebarCollapseLabel} title={collapsed ? t.sidebarExpandLabel : t.sidebarCollapseLabel}>
        {collapsed ? <CaretLineRight size={16} weight="regular" aria-hidden="true" /> : <CaretLineLeft size={16} weight="regular" aria-hidden="true" />}
      </button>
    </nav>
  );
}
