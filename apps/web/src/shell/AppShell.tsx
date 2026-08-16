import type { ReactNode } from 'react';
import { Sidebar } from './Sidebar';
import { Topbar } from './Topbar';
import './shell.css';

interface AppShellProps {
  children: ReactNode;
  onLogout?: () => void;
}

export function AppShell({ children, onLogout }: AppShellProps) {
  return (
    <div className="app-shell">
      <Topbar onLogout={onLogout} />
      <div className="app-shell-body">
        <Sidebar id="app-shell-sidebar" />
        <main className="app-shell-content">{children}</main>
      </div>
    </div>
  );
}
