import type { ReactNode } from 'react';
import { Sidebar } from './Sidebar';
import { Topbar } from './Topbar';
import { useIsCompactViewport } from './useIsCompactViewport';
import './shell.css';

interface AppShellProps {
  children: ReactNode;
  onLogout?: () => void;
}

export function AppShell({ children, onLogout }: AppShellProps) {
  const isCompact = useIsCompactViewport();

  return (
    <div className="app-shell" data-layout={isCompact ? 'compact' : 'expanded'}>
      <Topbar onLogout={onLogout} />
      <div className="app-shell-body">
        <Sidebar id="app-shell-sidebar" />
        <main className="app-shell-content">{children}</main>
      </div>
    </div>
  );
}
