import React from 'react';
import { createRoot } from 'react-dom/client';
import './styles.css';
import './theme/tokens.css';
import { LocaleProvider, useLocaleContext } from './i18n/LocaleProvider';
import { ThemeProvider } from './theme/ThemeProvider';
import { usePreferences } from './preferences/usePreferences';
import { fetchLiveness, type LivenessStatus } from './api/health';
import { AuthShell } from './auth/AuthShell';

function AppContent() {
  const { t } = useLocaleContext();
  const { locale, setLocale, mode, setMode } = usePreferences();
  const [apiStatus, setApiStatus] = React.useState<LivenessStatus | 'checking'>('checking');

  React.useEffect(() => {
    fetchLiveness().then(setApiStatus);
  }, []);

  const apiStatusLabels: Record<LivenessStatus | 'checking', string> = {
    checking: '…',
    ok: t.apiOk,
    unavailable: t.apiUnavailable,
  };
  const apiStatusLabel = apiStatusLabels[apiStatus];

  return (
    <main className="shell">
      <header>
        <strong>{t.title}</strong>
        <nav>
          <button onClick={() => setLocale(locale === 'pt-BR' ? 'en-US' : 'pt-BR')}>{locale}</button>
          <button onClick={() => setMode(mode === 'light' ? 'dark' : mode === 'dark' ? 'system' : 'light')}>
            {mode === 'system' ? t.themeSystem : mode === 'dark' ? t.themeDark : t.themeLight}
          </button>
        </nav>
      </header>
      <section className="hero">
        <h1>{t.title}</h1>
        <p>{t.subtitle}</p>
        <small>{t.foundationNote}</small>
        <p className="api-status">{apiStatusLabel}</p>
      </section>
      <AuthShell t={t} />
    </main>
  );
}

function App() {
  return (
    <LocaleProvider>
      <ThemeProvider>
        <AppContent />
      </ThemeProvider>
    </LocaleProvider>
  );
}

createRoot(document.getElementById('root')!).render(<App />);
