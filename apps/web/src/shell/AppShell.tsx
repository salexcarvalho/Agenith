import type { MouseEvent, ReactNode } from 'react';
import { useLocaleContext } from '../i18n/LocaleProvider';
import { RouteAnnouncer } from './RouteAnnouncer';
import { Sidebar } from './Sidebar';
import { Topbar } from './Topbar';
import './shell.css';

interface AppShellProps {
  children: ReactNode;
  onLogout?: () => void;
}

const CONTENT_ID = 'app-shell-main';

export function AppShell({ children, onLogout }: AppShellProps) {
  const { t } = useLocaleContext();

  return (
    <div className="app-shell">
      {/* First tab stop on every route. Without it a keyboard user crosses the language
          select, the theme control and all sidebar destinations before reaching content
          (WCAG 2.4.1). Hidden until focused, then it becomes a real, visible control. */}
      <a
        className="shell-skip-link"
        href={`#${CONTENT_ID}`}
        onClick={(event: MouseEvent<HTMLAnchorElement>) => {
          // Move focus without writing `#app-shell-main` into the address bar, where it would
          // ride along into every subsequent route and land in shared links.
          event.preventDefault();
          document.getElementById(CONTENT_ID)?.focus();
        }}
      >
        {t.shellSkipToContent}
      </a>
      <RouteAnnouncer />
      <Topbar onLogout={onLogout} />
      <div className="app-shell-body">
        <Sidebar id="app-shell-sidebar" />
        {/* tabIndex -1 so the skip target actually receives focus in every browser; without
            it Safari/Firefox move the scroll position but leave focus behind in the link. */}
        <main id={CONTENT_ID} className="app-shell-content" tabIndex={-1}>
          {children}
        </main>
      </div>
    </div>
  );
}
