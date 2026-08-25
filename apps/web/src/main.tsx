import React from 'react';
import { createRoot } from 'react-dom/client';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router';
import './styles.css';
import './theme/tokens.css';
import { LocaleProvider, useLocaleContext } from './i18n/LocaleProvider';
import { PreferencesProvider } from './preferences/PreferencesProvider';
import { ThemeProvider } from './theme/ThemeProvider';
import { fetchLiveness, type LivenessStatus } from './api/health';
import { AuthShell } from './auth/AuthShell';
import { listSessions, logout } from './auth/api/authClient';
import { BoardDetail } from './features/boards/BoardDetail';
import { GanttView } from './features/boards/GanttView';
import { ApprovalDetail } from './features/approvals/ApprovalDetail';
import { IdeaDetail } from './features/ideas/IdeaDetail';
import { TaskDetail } from './features/tasks/TaskDetail';
import { AppShell } from './shell/AppShell';
import { FeaturePage } from './shell/FeaturePage';
import { NAV_ITEMS } from './shell/routes';

type AuthStatus = 'checking' | 'authenticated' | 'unauthenticated';

function AppContent() {
  const { t } = useLocaleContext();
  const [apiStatus, setApiStatus] = React.useState<LivenessStatus | 'checking'>('checking');
  const [authStatus, setAuthStatus] = React.useState<AuthStatus>('checking');

  React.useEffect(() => {
    fetchLiveness().then(setApiStatus);
  }, []);

  React.useEffect(() => {
    listSessions()
      .then(() => setAuthStatus('authenticated'))
      .catch(() => setAuthStatus('unauthenticated'));
  }, []);

  async function handleLogout() {
    try {
      await logout();
    } finally {
      setAuthStatus('unauthenticated');
    }
  }

  if (authStatus === 'checking') {
    return (
      <main className="shell">
        <p className="api-status">…</p>
      </main>
    );
  }

  if (authStatus === 'authenticated') {
    // Mounted here, not above the auth gate: hydration is `GET /users/me/preferences`, which only
    // answers for a signed-in caller. Mounted higher it would run once, pre-auth, get a 401 and
    // never retry — so a preference chosen after signing in would never reach the server.
    return (
      <PreferencesProvider>
      <AppShell onLogout={handleLogout}>
        <Routes>
          <Route path="/" element={<Navigate to={NAV_ITEMS[0].path} replace />} />
          {NAV_ITEMS.map((item) => (
            <Route key={item.path} path={item.path} element={<FeaturePage item={item} />} />
          ))}
          <Route path="/ideas/:ideaId" element={<IdeaDetail />} />
          <Route path="/boards/:boardId" element={<BoardDetail />} />
          <Route path="/boards/:boardId/gantt" element={<GanttView />} />
          <Route path="/approvals/:requestId" element={<ApprovalDetail />} />
          <Route path="/tasks/:taskId" element={<TaskDetail />} />
          {/* `/ai-admin` was a mix of organization settings and a usage report. The settings
              moved to /settings and /integrations; what stayed is the report, renamed. */}
          <Route path="/ai-admin" element={<Navigate to="/ai-usage" replace />} />
          <Route path="*" element={<Navigate to={NAV_ITEMS[0].path} replace />} />
        </Routes>
      </AppShell>
      </PreferencesProvider>
    );
  }

  const apiStatusLabels: Record<LivenessStatus | 'checking', string> = {
    checking: '…',
    ok: t.apiOk,
    unavailable: t.apiUnavailable,
  };

  return (
    <main className="shell">
      <section className="hero">
        <h1>{t.title}</h1>
        <p>{t.subtitle}</p>
        <small>{t.foundationNote}</small>
        <p className="api-status">{apiStatusLabels[apiStatus]}</p>
      </section>
      <AuthShell t={t} onAuthenticated={() => setAuthStatus('authenticated')} />
    </main>
  );
}

function App() {
  return (
    <LocaleProvider>
      <ThemeProvider>
        <BrowserRouter>
          <AppContent />
        </BrowserRouter>
      </ThemeProvider>
    </LocaleProvider>
  );
}

createRoot(document.getElementById('root')!).render(<App />);
