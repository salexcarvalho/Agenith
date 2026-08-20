import { CaretLineLeft, CaretLineRight } from '@phosphor-icons/react';
import { useEffect, useId, useRef } from 'react';
import { Link, useLocation } from 'react-router';
import { useLocaleContext } from '../i18n/LocaleProvider';
import { NAV_ITEMS, NAV_SECTION_LABEL_KEYS, type NavItem, type NavSection } from './routes';
import { useSidebarCollapse } from './useSidebarCollapse';

interface SidebarProps {
  id?: string;
}

interface NavGroup {
  section?: NavSection;
  items: NavItem[];
}

/** Consecutive runs of items sharing a `section`, in NAV_ITEMS order. Runs, not a group-by:
 *  Notifications and Settings sit unsectioned *after* team-connections, and a group-by would
 *  hoist them next to Overview and Projects. */
function groupNavItems(items: NavItem[]): NavGroup[] {
  return items.reduce<NavGroup[]>((groups, item) => {
    const last = groups[groups.length - 1];
    if (last && last.section === item.section) {
      last.items.push(item);
      return groups;
    }
    groups.push({ section: item.section, items: [item] });
    return groups;
  }, []);
}

export function Sidebar({ id }: SidebarProps) {
  const { t } = useLocaleContext();
  const location = useLocation();
  const { collapsed, toggle } = useSidebarCollapse();
  const labelIdPrefix = useId();
  const groupsRef = useRef<HTMLDivElement>(null);

  const groups = groupNavItems(NAV_ITEMS);

  // Under 768px the nav is a single scrolling row, so the current destination can sit past
  // the right edge on load. This adjusts scroll position only — layout stays CSS-owned — and
  // it no-ops on desktop, where the column never overflows horizontally.
  useEffect(() => {
    const row = groupsRef.current;
    if (!row || row.scrollWidth <= row.clientWidth) return;

    const active = row.querySelector<HTMLElement>('[aria-current="page"]');
    active?.scrollIntoView({ inline: 'center', block: 'nearest', behavior: 'auto' });
  }, [location.pathname]);

  return (
    <nav id={id} className="shell-sidebar" aria-label={t.shellNavLabel} data-collapsed={collapsed}>
      <div className="shell-nav-groups" ref={groupsRef}>
        {groups.map((group, groupIndex) => {
          // One list per group, named by a real heading. The previous shape put the group
          // name inside `role="separator"`, which never exposes its text as an accessible
          // name — the three section names simply did not exist for assistive tech, and the
          // nav read as one flat list of 17 destinations.
          const labelId = group.section ? `${labelIdPrefix}-${group.section}` : undefined;

          return (
            <div className="shell-nav-group" key={group.section ?? `unsectioned-${groupIndex}`}>
              {group.section && (
                // A <div>, not a heading. `aria-labelledby` names the list from any element,
                // and headings here would land *before* the page's <h1> in document order —
                // every screen's outline read h2, h2, h2, h1, and heading navigation hit three
                // section labels before the page title.
                <div className="shell-nav-section-label" id={labelId}>
                  {t[NAV_SECTION_LABEL_KEYS[group.section]]}
                </div>
              )}
              <ul aria-labelledby={labelId}>
                {group.items.map((item) => {
                  const isActive = location.pathname === item.path;
                  const Icon = item.icon;

                  return (
                    <li key={item.path}>
                      <Link
                        to={item.path}
                        aria-current={isActive ? 'page' : undefined}
                        title={collapsed ? t[item.labelKey] : undefined}
                        className={item.available ? 'shell-nav-link' : 'shell-nav-link shell-nav-link-unavailable'}
                      >
                        <Icon className="shell-nav-icon" size={18} weight="regular" aria-hidden="true" />
                        {/* Collapsed hides the label visually but keeps it in the accessibility
                            tree. `display: none` used to drop it entirely, leaving `title` as the
                            only name — unreliable on touch and in several screen-reader modes. */}
                        <span className="shell-nav-label">{t[item.labelKey]}</span>
                        {!item.available && <span className="shell-nav-badge">{t.notYetAvailable}</span>}
                      </Link>
                    </li>
                  );
                })}
              </ul>
            </div>
          );
        })}
      </div>
      <button
        type="button"
        className="shell-sidebar-collapse-toggle"
        onClick={toggle}
        aria-label={collapsed ? t.sidebarExpandLabel : t.sidebarCollapseLabel}
        aria-expanded={!collapsed}
      >
        {collapsed ? (
          <CaretLineRight size={16} weight="regular" aria-hidden="true" />
        ) : (
          <CaretLineLeft size={16} weight="regular" aria-hidden="true" />
        )}
      </button>
    </nav>
  );
}
